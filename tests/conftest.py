"""Shared pytest fixtures for the real-app tests (user A, user B, admin, factories).

The app is built lazily: tests that do not request ``webui_app`` never import
``open_webui``.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fixtures.webui_app import ObjectFactories, build_webui_app  # noqa: E402


@pytest.fixture(scope="session")
def webui_app():
    handle = build_webui_app()
    yield handle
    handle.close()


@pytest.fixture(scope="session")
def client(webui_app):
    from fastapi.testclient import TestClient

    with TestClient(webui_app.app) as c:
        yield c


@pytest.fixture(scope="session")
def user_a(webui_app):
    return webui_app.users["user_a"]


@pytest.fixture(scope="session")
def user_b(webui_app):
    return webui_app.users["user_b"]


@pytest.fixture(scope="session")
def admin(webui_app):
    return webui_app.users["admin"]


@pytest.fixture(scope="session")
def factories(webui_app):
    return ObjectFactories
