"""Test fixtures: Mock_OIDC, mock OpenAI-compatible backend, temporary SQLite DB."""

from .mock_oidc import MockOIDC, SCENARIOS, verify_rs256  # noqa: F401
from .mock_openai import MockOpenAI  # noqa: F401
from .temp_db import TempSQLiteDB  # noqa: F401

try:  # pytest fixtures, available only when pytest is installed
    import pytest

    @pytest.fixture
    def mock_oidc():
        with MockOIDC() as server:
            yield server

    @pytest.fixture
    def mock_openai():
        with MockOpenAI() as server:
            yield server

    @pytest.fixture
    def temp_db():
        with TempSQLiteDB() as db:
            yield db
except ImportError:  # pragma: no cover
    pass
