"""No automatic model downloads: only the administrator installs models by hand.

Static checks on the image files and a behavioral check on get_model_path.
See docs/operations.md (AI models: manual installation only).
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DOCKERFILE = (ROOT / "Dockerfile").read_text(encoding="utf-8")
COMPOSE = (ROOT / "docker-compose.yaml").read_text(encoding="utf-8")
START_SH = (ROOT / "backend" / "start.sh").read_text(encoding="utf-8") + (
    ROOT / "backend" / "start.py"
).read_text(encoding="utf-8")


def _code_lines(text):
    return [ln for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]


@pytest.mark.parametrize(
    "pattern",
    [r"SentenceTransformer\(", r"WhisperModel\(", r"snapshot_download", r"hf_hub_download", r"huggingface-cli"],
)
def test_dockerfile_does_not_download_models(pattern):
    hits = [ln for ln in _code_lines(DOCKERFILE) if re.search(pattern, ln)]
    assert hits == [], hits


@pytest.mark.parametrize(
    "line",
    [
        "OFFLINE_MODE=true",
        "HF_HUB_OFFLINE=1",
        "TRANSFORMERS_OFFLINE=1",
        "RAG_EMBEDDING_MODEL_AUTO_UPDATE=false",
        "RAG_RERANKING_MODEL_AUTO_UPDATE=false",
        "WHISPER_MODEL_AUTO_UPDATE=false",
    ],
)
def test_dockerfile_defaults_to_offline(line):
    assert line in DOCKERFILE


@pytest.mark.parametrize(
    "line",
    [
        'OFFLINE_MODE: "${OFFLINE_MODE:-true}"',
        'RAG_EMBEDDING_MODEL_AUTO_UPDATE: "false"',
        'RAG_RERANKING_MODEL_AUTO_UPDATE: "false"',
        'WHISPER_MODEL_AUTO_UPDATE: "false"',
    ],
)
def test_compose_defaults_to_offline(line):
    assert line in COMPOSE


@pytest.mark.parametrize("pattern", [r"playwright install", r"nltk\.download", r"\bcurl\b", r"SPACE_ID"])
def test_start_script_downloads_nothing(pattern):
    hits = [ln for ln in _code_lines(START_SH) if re.search(pattern, ln)]
    assert hits == [], hits


def test_get_model_path_never_goes_online_in_offline_mode(webui_app, monkeypatch):
    # webui_app configures the test environment before open_webui is imported.
    import open_webui.retrieval.utils as utils
    from huggingface_hub.errors import LocalEntryNotFoundError

    calls = []

    def fake_snapshot_download(**kwargs):
        calls.append(kwargs)
        raise LocalEntryNotFoundError("not cached")

    monkeypatch.setattr(utils, "OFFLINE_MODE", True)
    monkeypatch.setattr(utils, "snapshot_download", fake_snapshot_download)

    # Even when an update is requested, offline mode only reads local files.
    assert utils.get_model_path("sentence-transformers/all-MiniLM-L6-v2", True) == (
        "sentence-transformers/all-MiniLM-L6-v2"
    )
    assert calls and all(c["local_files_only"] is True for c in calls)
