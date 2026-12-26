"""All settings come from environment variables. The defaults need no key and no model."""
import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _env(name, default):
    return field(default_factory=lambda: os.environ.get(name, default))


@dataclass
class Settings:
    docs_dir: str = _env("SD_DOCS_DIR", str(ROOT / "company"))
    db_path: str = _env("SD_DB", str(ROOT / "data" / "support.db"))
    retrieval: str = _env("SD_RETRIEVAL", "bm25")          # bm25 | hybrid
    answerer: str = _env("SD_ANSWERER", "extractive")      # extractive | ollama
    ollama_url: str = _env("SD_OLLAMA_URL", "http://127.0.0.1:11434")
    llm_model: str = _env("SD_LLM_MODEL", "qwen2.5:1.5b")
    embed_model: str = _env("SD_EMBED_MODEL", "nomic-embed-text")
    reviewer_token: str = _env("SD_REVIEWER_TOKEN", "")
    n8n_url: str = _env("SD_N8N_URL", "http://127.0.0.1:5678")
    # Text processing and refusal thresholds (chosen on the dev questions only).
    normalize: bool = True
    min_coverage: float = 0.34
    min_similarity: float = 0.65
    # Field order of the model's JSON output. See "One improvement" in the README.
    answer_first: bool = True
    # Only let the model cite ids that were retrieved, and at least one.
    constrain_sources: bool = True
    # Suspicious messages never reach the model: they get quoted document text instead.
    screen_model_input: bool = True
