"""Loads markdown files and splits them into one chunk per '##' section."""
import re
from dataclasses import dataclass
from pathlib import Path

MAX_DOC_BYTES = 200_000


@dataclass(frozen=True)
class Chunk:
    id: str        # "returns#return-window"
    doc: str       # "returns"
    title: str     # "Returns and refunds > Return window"
    text: str


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def split_markdown(doc, raw):
    title, heading, lines, chunks = doc, None, [], []

    def flush():
        body = " ".join(line.strip() for line in lines if line.strip())
        if body:
            name = heading or "intro"
            chunks.append(Chunk(f"{doc}#{slug(name)}", doc, f"{title} > {name}", body))
        lines.clear()

    for line in raw.splitlines():
        if line.startswith("## "):
            flush()
            heading = line[3:].strip()
        elif line.startswith("# "):
            title = line[2:].strip()
        else:
            lines.append(line)
    flush()
    return chunks


def load_documents(folder):
    chunks = []
    for path in sorted(Path(folder).glob("*.md")):
        if path.stat().st_size > MAX_DOC_BYTES:
            raise ValueError(f"{path.name} is larger than {MAX_DOC_BYTES} bytes")
        chunks += split_markdown(path.stem, path.read_text(encoding="utf-8"))
    if not chunks:
        raise ValueError(f"no documents found in {folder}")
    return chunks
