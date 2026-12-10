"""Postgres + pgvector sidecar for the E2E stacks (the image needs a vector store).

Creates a private Docker network, starts the ``rocket-web-postgres`` image on it and gives the
Rocket Web container the network name and the ``PGVECTOR_DB_URL``. Nothing is
published on the host. ``stop()`` removes the container and the network.
"""

from __future__ import annotations

import os
import subprocess
import time
import uuid

# Official postgres:19 + pgvector, built by `docker compose build postgres`.
PGVECTOR_IMAGE = os.environ.get("ROCKET_WEB_POSTGRES_IMAGE", "rocket-web-postgres:1.0.0")


class PgvectorSidecar:
    def __init__(self, docker: str = "docker") -> None:
        suffix = uuid.uuid4().hex[:8]
        self.docker = docker
        self.network = f"rocket-web-e2e-net-{suffix}"
        self.name = f"rocket-web-e2e-pg-{suffix}"
        self.url = f"postgresql://e2e:e2e-not-a-real-secret@{self.name}:5432/e2e"

    def _run(self, *args: str, timeout: int = 120) -> subprocess.CompletedProcess:
        return subprocess.run([self.docker, *args], capture_output=True, text=True, timeout=timeout)

    def start(self, timeout_s: int = 90) -> "PgvectorSidecar":
        self._run("network", "create", self.network)
        res = self._run(
            "run", "-d", "--name", self.name, "--network", self.network,
            "-e", "POSTGRES_USER=e2e", "-e", "POSTGRES_PASSWORD=e2e-not-a-real-secret", "-e", "POSTGRES_DB=e2e",
            PGVECTOR_IMAGE, timeout=600,
        )
        if res.returncode != 0:
            self.stop()
            raise RuntimeError(f"pgvector sidecar failed to start: {res.stderr.strip()}")
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            ok = self._run("exec", self.name, "pg_isready", "-U", "e2e", "-d", "e2e", timeout=15)
            if ok.returncode == 0:
                self._run("exec", self.name, "psql", "-U", "e2e", "-d", "e2e", "-c", "CREATE EXTENSION IF NOT EXISTS vector;")
                return self
            time.sleep(1)
        self.stop()
        raise RuntimeError("pgvector sidecar not ready in time")

    def env(self) -> dict:
        return {"VECTOR_DB": "pgvector", "PGVECTOR_DB_URL": self.url}

    def stop(self) -> None:
        self._run("rm", "-f", self.name)
        self._run("network", "rm", self.network)