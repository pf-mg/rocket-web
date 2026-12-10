"""DEFAULT_LOCALE from the environment applies on a fresh database (spec rocket-web-svelte5, task 15.1).

The base project shipped ``ui.default_locale = ""`` in DEFAULT_CONFIG; an empty
string counts as a persisted value, so DEFAULT_LOCALE was ignored until someone
saved it. A value really persisted in the config table still wins.
**Validates: Requirements 7.12**
"""
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"


def _locale(tmp_path, env_locale: str, persisted: str | None = None) -> str:
    data_dir = tmp_path / "data"
    data_dir.mkdir(exist_ok=True)
    if persisted is not None:  # first process writes the config row, the second one reads it
        _run(data_dir, env_locale, (
            "from open_webui import config\n"
            "c = dict(config.CONFIG_DATA)\n"
            f"c['ui'] = {{**c.get('ui', {{}}), 'default_locale': {persisted!r}}}\n"
            "config.save_to_db(c)\n"
        ))
    out = _run(data_dir, env_locale, "from open_webui import config\nprint('LOCALE=' + str(config.DEFAULT_LOCALE))\n")
    return [line for line in out.splitlines() if line.startswith("LOCALE=")][-1][len("LOCALE="):]


def _run(data_dir, env_locale: str, code: str) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith("DATABASE_") and k != "DEFAULT_LOCALE"}
    env.update({
        "DATA_DIR": str(data_dir),
        "PYTHONPATH": str(BACKEND),
        "ENABLE_PERSISTENT_CONFIG": "true",
        "VECTOR_DB": "test-stub",
        "DEFAULT_LOCALE": env_locale,
    })
    r = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, cwd=BACKEND)
    assert r.returncode == 0, r.stderr[-2000:]
    return r.stdout


def test_env_default_locale_applies_on_fresh_database(tmp_path):
    assert _locale(tmp_path, "pt-BR") == "pt-BR"


def test_persisted_default_locale_still_wins(tmp_path):
    assert _locale(tmp_path, "pt-BR", persisted="fr-FR") == "fr-FR"
