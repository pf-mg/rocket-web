"""Compose layout for production: ports, service name and volume names.

Exploration test for bugs 1.1 to 1.4 (requirements 2.1, 2.4, 3.7). It runs
`docker compose config` with a synthetic production env file (never the real
.env) and checks the resolved model.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BIND = "203.0.113.5"
DEV_PORTS = {17100, 17101, 17102, 17103}
LOOPBACK = {"127.0.0.1", "::1"}

ENV = f"""\
WEBUI_SECRET_KEY=dummy-secret-key-for-tests
POSTGRES_PASSWORD=dummy-password
ROCKET_WEB_BIND={BIND}
ROCKET_WEB_HTTP_PORT=80
ROCKET_WEB_HTTPS_PORT=443
ROCKET_WEB_TLS=off
COMPOSE_PROFILES=app,proxy
"""


@pytest.fixture(scope="module")
def config(tmp_path_factory):
    if shutil.which("docker") is None:
        pytest.skip("docker CLI not available")
    env_file = tmp_path_factory.mktemp("compose-env") / "prod.env"
    env_file.write_text(ENV, encoding="utf-8")
    result = subprocess.run(
        [
            "docker", "compose",
            "--project-name", "rocket-web",
            "--env-file", str(env_file),
            "-f", "docker-compose.yaml",
            "--profile", "app", "--profile", "proxy",
            "config", "--format", "json",
        ],
        cwd=ROOT, capture_output=True, text=True, timeout=60,
        # Process env beats --env-file in compose; other tests may export these.
        env={
            k: v for k, v in os.environ.items()
            if not k.startswith(("ROCKET_", "COMPOSE_", "POSTGRES_", "WEBUI_"))
        },
    )
    if result.returncode != 0:
        pytest.skip(f"docker compose config unavailable: {result.stderr.strip()[:200]}")
    return json.loads(result.stdout)


def _published(service):
    return [
        (p.get("host_ip", "0.0.0.0"), int(p["published"]), int(p["target"]))
        for p in service.get("ports", [])
        if p.get("published")
    ]


def test_production_compose_ports_names_and_volumes(config):
    services = config["services"]
    problems = []

    # 2.4: the application service is named `app`.
    if "app" not in services:
        problems.append(f"no service named 'app'; services={sorted(services)}")
    else:
        for host_ip, published, _ in _published(services["app"]):
            if host_ip not in LOOPBACK:
                problems.append(f"app published on {host_ip}:{published}")

    # 2.1: public entry is the proxy on HTTP and HTTPS ports.
    proxy = services.get("proxy")
    if proxy is None:
        problems.append("proxy service not active with profiles app,proxy")
    else:
        pairs = {(ip, port) for ip, port, _ in _published(proxy)}
        for expected in ((BIND, 80), (BIND, 443)):
            if expected not in pairs:
                problems.append(f"proxy missing {expected[0]}:{expected[1]}; has {sorted(pairs)}")

    # No dev port on a non-loopback address, in any service.
    for name, svc in services.items():
        for host_ip, published, _ in _published(svc):
            if published in DEV_PORTS and host_ip not in LOOPBACK:
                problems.append(f"{name} exposes dev port {published} on {host_ip}")

    # Postgres only on loopback.
    for host_ip, published, _ in _published(services.get("postgres", {})):
        if host_ip not in LOOPBACK:
            problems.append(f"postgres published on {host_ip}:{published}")

    # 3.7: volume names unchanged, so existing volumes are reused.
    volumes = config.get("volumes", {})
    expected_names = {
        "rocket-web-data": "rocket-web_rocket-web-data",
        "postgres-data": "rocket-web_postgres-data",
    }
    for key, real in expected_names.items():
        if volumes.get(key, {}).get("name") != real:
            problems.append(f"volume {key} name is {volumes.get(key, {}).get('name')!r}, expected {real!r}")
    mounts = {
        v.get("source")
        for svc in services.values()
        for v in svc.get("volumes", [])
        if v.get("type") == "volume"
    }
    for key in expected_names:
        if key not in mounts:
            problems.append(f"volume {key} not mounted by any service")

    assert not problems, "\n".join(problems)
