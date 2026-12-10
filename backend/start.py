"""Rocket Web launcher (replaces upstream start.sh; the image has no shell).

- Downloads nothing (no browsers, NLTK data or models).
- Uses WEBUI_SECRET_KEY from the environment; without it, keeps a random key in
  .webui_secret_key next to this file, like upstream.
- Execs uvicorn with the same arguments as upstream.
"""
import base64
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEY_FILE = HERE / ".webui_secret_key"


def secret_key(env) -> str:
    if env.get("WEBUI_SECRET_KEY") or env.get("WEBUI_JWT_SECRET_KEY"):
        return env.get("WEBUI_SECRET_KEY", "")
    print("Loading WEBUI_SECRET_KEY from file, not provided as an environment variable.")
    if not KEY_FILE.exists():
        print("Generating WEBUI_SECRET_KEY")
        KEY_FILE.write_text(base64.b64encode(os.urandom(12)).decode() + "\n")
    print(f"Loading WEBUI_SECRET_KEY from {KEY_FILE.name}")
    return KEY_FILE.read_text().strip()


def build(env):
    env = dict(env)
    if env.get("WEB_LOADER_ENGINE", "").lower() == "playwright" and not env.get("PLAYWRIGHT_WS_URL"):
        print("WEB_LOADER_ENGINE=playwright needs PLAYWRIGHT_WS_URL; browsers are not installed in this image.",
              file=sys.stderr)
    env["WEBUI_SECRET_KEY"] = secret_key(env)
    if env.get("USE_CUDA_DOCKER", "").lower() == "true":
        site = Path(sys.prefix) / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages"
        extra = f"{site}/torch/lib:{site}/nvidia/cudnn/lib"
        env["LD_LIBRARY_PATH"] = f"{env['LD_LIBRARY_PATH']}:{extra}" if env.get("LD_LIBRARY_PATH") else extra
    argv = [
        sys.executable, "-m", "uvicorn", "open_webui.main:app",
        "--host", env.get("HOST") or "0.0.0.0",
        "--port", env.get("PORT") or "8080",
        "--forwarded-allow-ips", "*",
        "--workers", env.get("UVICORN_WORKERS") or "1",
    ]
    return argv, env


def main():
    os.chdir(HERE)
    argv, env = build(os.environ)
    os.execve(argv[0], argv, env)


if __name__ == "__main__":
    main()
