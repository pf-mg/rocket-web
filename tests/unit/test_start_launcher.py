"""backend/start.py: same launch contract as upstream start.sh."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("rocket_start", ROOT / "backend" / "start.py")
start = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(start)


def test_uses_env_secret_and_upstream_uvicorn_args():
    argv, env = start.build({"WEBUI_SECRET_KEY": "s3cr3t", "PORT": "9000", "UVICORN_WORKERS": "2"})
    assert env["WEBUI_SECRET_KEY"] == "s3cr3t"
    assert argv[1:] == [
        "-m", "uvicorn", "open_webui.main:app",
        "--host", "0.0.0.0", "--port", "9000",
        "--forwarded-allow-ips", "*", "--workers", "2",
    ]


def test_generates_and_reuses_key_file(tmp_path, monkeypatch):
    monkeypatch.setattr(start, "KEY_FILE", tmp_path / ".webui_secret_key")
    first = start.build({})[1]["WEBUI_SECRET_KEY"]
    second = start.build({})[1]["WEBUI_SECRET_KEY"]
    assert first and first == second


def test_dockerfile_runs_launcher_without_shell():
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert 'CMD ["python3", "start.py"]' in text
    assert 'HEALTHCHECK CMD ["python3"' in text
