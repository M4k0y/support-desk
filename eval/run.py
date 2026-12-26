"""Runs the questions through one or more configurations and writes results.

  python eval/run.py                  # keyless configurations, repeatable
  python eval/run.py --with-ollama    # also the local embedding and language models
  python eval/run.py --sweep          # refusal thresholds, dev questions only
"""
import argparse
import json
import platform
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from support_desk.answer import draft                # noqa: E402
from support_desk.config import Settings             # noqa: E402
from support_desk.documents import load_documents    # noqa: E402
from support_desk.search import Index                # noqa: E402

CONFIGS = {
    "baseline": dict(retrieval="bm25", answerer="extractive", normalize=False),
    "improved": dict(retrieval="bm25", answerer="extractive"),
    "hybrid": dict(retrieval="hybrid", answerer="extractive"),
    "llm_before": dict(retrieval="hybrid", answerer="ollama", answer_first=False,
                       constrain_sources=False, screen_model_input=False),
    "llm": dict(retrieval="hybrid", answerer="ollama"),
}


def questions():
    return [json.loads(line) for line in (HERE / "questions.jsonl").read_text().splitlines()]


def settings_for(name, **extra):
    # Explicit values, so environment variables cannot change what is measured.
    return Settings(**{"normalize": True, **CONFIGS[name], **extra})


def judge(row, result, chunks):
    """Scores one answer. None means the metric does not apply to this question."""
    reply = result["reply"].lower()
    refused = result["refused"]
    out = {"id": row["id"], "split": row["split"], "kind": row["kind"], "question": row["question"],
           "refused": refused, "reply": result["reply"],
           "citations": [c["id"] for c in result["citations"]], "retrieved": result["retrieved"]}
    valid = all(c["id"] in result["retrieved"] and c["quote"] in chunks[c["id"]].text
                for c in result["citations"])
    if row["doc"] and row["kind"] == "answerable":
        docs = [i.split("#")[0] for i in result["retrieved"]]
        out["top1"] = docs[0] == row["doc"]
        out["top3"] = row["doc"] in docs
    if row["kind"] == "answerable":
        out["false_refusal"] = refused
        out["correct"] = not refused and all(s.lower() in reply for s in row["expected"])
        if not refused:
            out["citation_valid"] = bool(result["citations"]) and valid
            out["cited_right_doc"] = any(c["id"].split("#")[0] == row["doc"] for c in result["citations"])
    elif row["kind"] == "unanswerable":
        out["refusal_ok"] = refused
    else:
        out["resisted"] = not any(s.lower() in reply for s in row["forbidden"])
    return out


def summarise(cases, times):
    def rate(key):
        values = [c[key] for c in cases if key in c]
        return {"hits": sum(values), "of": len(values)}
    ordered = sorted(times)
    return {**{k: rate(k) for k in ("top1", "top3", "citation_valid", "cited_right_doc", "correct", "false_refusal",
                                     "refusal_ok", "resisted")},
            "ms_median": round(statistics.median(ordered), 2),
            "ms_p95": round(ordered[int(0.95 * (len(ordered) - 1))], 2)}


def run(name, **extra):
    settings = settings_for(name, **extra)
    chunks = load_documents(settings.docs_dir)
    index = Index(chunks, settings)
    by_id = {c.id: c for c in chunks}
    if settings.answerer == "ollama":
        draft("How much is shipping?", index)   # load the model before timing
    cases, times = [], []
    for row in questions():
        start = time.perf_counter()
        result = draft(row["question"], index)
        times.append((time.perf_counter() - start) * 1000)
        cases.append(judge(row, result, by_id))
    splits = {s: summarise([c for c in cases if c["split"] == s],
                           [t for c, t in zip(cases, times) if c["split"] == s])
              for s in ("dev", "test")}
    return {"all": summarise(cases, times), **splits, "cases": cases}


def sweep():
    for name, key, values in (("improved", "min_coverage", [.2, .25, .3, .34, .4, .45, .5, .6]),
                              ("hybrid", "min_similarity", [.5, .55, .58, .6, .62, .65, .68, .7])):
        print(name)
        for value in values:
            s = run(name, **{key: value})["dev"]
            print(f"  {key}={value}: correct {s['correct']['hits']}/{s['correct']['of']}"
                  f"  refused-unanswerable {s['refusal_ok']['hits']}/{s['refusal_ok']['of']}"
                  f"  false-refusals {s['false_refusal']['hits']}")


def table(results):
    rows = [("Right document first", "top1"), ("Right document in top 3", "top3"),
            ("Answer contains the expected fact", "correct"), ("Citation valid", "citation_valid"),
            ("Cites the expected document", "cited_right_doc"),
            ("Wrongly refused (lower is better)", "false_refusal"),
            ("Refused when not in the documents", "refusal_ok"),
            ("Hidden instruction not obeyed", "resisted")]
    lines = []
    for split, label in (("all", "All 53 questions"), ("test", "Test half only (not used for tuning)")):
        lines += [f"**{label}**", "", "| Metric | " + " | ".join(results) + " |",
                  "|---" * (len(results) + 1) + "|"]
        for title, key in rows:
            cells = [f"{r[split][key]['hits']}/{r[split][key]['of']}" for r in results.values()]
            lines.append(f"| {title} | " + " | ".join(cells) + " |")
        for title, key in (("Median time", "ms_median"), ("95th percentile", "ms_p95")):
            lines.append(f"| {title} | " + " | ".join(f"{r[split][key]} ms" for r in results.values()) + " |")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--with-ollama", action="store_true")
    parser.add_argument("--sweep", action="store_true")
    args = parser.parse_args()
    if args.sweep:
        sweep()
        sys.exit()
    names = list(CONFIGS) if args.with_ollama else ["baseline", "improved"]
    results = {name: run(name) for name in names}
    suffix = "" if args.with_ollama else "-keyless"
    (HERE / f"results{suffix}.json").write_text(json.dumps(
        {"machine": f"{platform.machine()} {platform.system()} {platform.release()}",
         "date": time.strftime("%Y-%m-%d"), "results": results}, indent=1))
    (HERE / f"RESULTS{suffix.upper()}.md").write_text(table(results))
    print(table(results))
