"""Property 7: a model chain requires access to every link (bug condition exploration).

Bug 1.9: completions check access only to the model the caller names, never to
the base models behind it (``base_model_id`` chain). The ``bypass_filter``
parameter of the OpenAI completion route is also reachable as a query
parameter, and explicit backend indices (``/openai/models/{idx}``, the
``urlIdx`` of a model) are not checked against the configured or enabled
connections.

Setup per example: user A owns a chain ``m0 -> m1 -> ... -> terminal`` (the
terminal is the backend model ``base-x``, no base, or a back-reference that
makes a cycle). Each link is public, shared with B, or private. User B posts a
completion for ``m0``. The upstream HTTP call is stubbed (no network), and the
stub records which model would reach the provider.

Reference model (written here, independent of the app): the call is allowed if
and only if B can read every link of the chain, following ``base_model_id``
until the chain ends or a link repeats.

Channels checked: ``POST /openai/chat/completions``, the same with
``?bypass_filter=true`` and ``POST /api/chat/completions``. Ollama is not
covered (removed by task 6.4).

Properties that fail today carry ``xfail(strict=True)`` and lose the marker
when task 10.4 lands the fix. Each example is run under a time limit, so a
non-terminating cycle shows up as a failure.

**Validates: Requirements 2.9**
"""

from __future__ import annotations

import copy
import uuid
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from types import SimpleNamespace

import pytest
from hypothesis import Phase, given, settings, strategies as st

NO_SHRINK = (Phase.explicit, Phase.reuse, Phase.generate)
BACKEND_MODEL = "base-x"
UPSTREAM_URL = "http://upstream.test/v1"
DISABLED_URL = "http://disabled.test/v1"
TIME_LIMIT = 30

# Mutable state read by the stubs (set per example).
CALLS: list[dict] = []
CURRENT: dict = {"ids": [], "url_idx": {}}


# --------------------------------------------------------------------------
# Upstream stubs (no network)
# --------------------------------------------------------------------------


class _FakeResponse:
    status = 200
    headers = {"Content-Type": "application/json"}

    def __init__(self, payload):
        self._payload = payload

    async def json(self):
        return self._payload

    async def text(self):
        return "ok"

    def raise_for_status(self):
        return None

    def close(self):
        return None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


class _FakeSession:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    def get(self, url, headers=None, **kwargs):
        CALLS.append({"method": "GET", "url": url, "model": None})
        return _FakeResponse({"object": "list", "data": [{"id": BACKEND_MODEL}]})

    async def request(self, method, url, data=None, headers=None, **kwargs):
        import json

        model = None
        try:
            model = json.loads(data).get("model")
        except Exception:
            pass
        CALLS.append({"method": method, "url": url, "model": model})
        return _FakeResponse(
            {
                "id": "x",
                "object": "chat.completion",
                "model": model,
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": "ok"},
                    }
                ],
            }
        )

    async def close(self):
        return None


async def _fake_get_all_models(request, user=None):
    ids = CURRENT["ids"] + [BACKEND_MODEL]
    data = [
        {
            "id": mid,
            "name": mid,
            "object": "model",
            "owned_by": "openai",
            "openai": {"id": mid},
            "urlIdx": CURRENT["url_idx"].get(mid, 0),
        }
        for mid in ids
    ]
    request.app.state.OPENAI_MODELS = {m["id"]: m for m in data}
    return {"data": data}


@pytest.fixture(scope="module", autouse=True)
def _app_env(webui_app):
    import aiohttp

    from open_webui.routers import openai as openai_router

    state = webui_app.app.state
    config = state.config
    saved = {
        k: copy.deepcopy(getattr(config, k))
        for k in (
            "ENABLE_OPENAI_API",
            "OPENAI_API_BASE_URLS",
            "OPENAI_API_KEYS",
            "OPENAI_API_CONFIGS",
        )
    }
    config.ENABLE_OPENAI_API = True
    config.OPENAI_API_BASE_URLS = [UPSTREAM_URL, DISABLED_URL]
    config.OPENAI_API_KEYS = ["k0", "k1"]
    config.OPENAI_API_CONFIGS = {"1": {"enable": False}}

    mp = pytest.MonkeyPatch()
    mp.setattr(
        openai_router,
        "aiohttp",
        SimpleNamespace(
            ClientSession=_FakeSession,
            ClientTimeout=aiohttp.ClientTimeout,
            ClientError=aiohttp.ClientError,
        ),
    )
    mp.setattr(openai_router, "get_all_models", _fake_get_all_models)
    yield
    mp.undo()
    for k, v in saved.items():
        setattr(config, k, v)
    state.MODELS = {}
    state.OPENAI_MODELS = {}


# --------------------------------------------------------------------------
# World and reference model
# --------------------------------------------------------------------------

KINDS = ["public", "shared", "private"]


def _access_control(kind: str, b_id: str):
    if kind == "public":
        return None
    if kind == "shared":
        return {
            "read": {"group_ids": [], "user_ids": [b_id]},
            "write": {"group_ids": [], "user_ids": []},
        }
    return {}


@st.composite
def chains(draw):
    n = draw(st.integers(min_value=1, max_value=4))
    kinds = draw(st.lists(st.sampled_from(KINDS), min_size=n, max_size=n))
    terminal = draw(st.sampled_from(["backend", "none", "cycle"]))
    cycle_to = draw(st.integers(min_value=0, max_value=n - 1))
    return SimpleNamespace(n=n, kinds=kinds, terminal=terminal, cycle_to=cycle_to)


def _build(factories, a, b, chain):
    """Create the chain; returns (ids, {id: (base, kind)})."""
    ids = [f"chain-{uuid.uuid4().hex[:10]}-{i}" for i in range(chain.n)]
    records: dict[str, tuple] = {}
    for i, mid in enumerate(ids):
        if i + 1 < chain.n:
            base = ids[i + 1]
        elif chain.terminal == "backend":
            base = BACKEND_MODEL
        elif chain.terminal == "cycle":
            base = ids[chain.cycle_to]
        else:
            base = None
        factories.model(
            a,
            model_id=mid,
            base_model_id=base,
            access_control=_access_control(chain.kinds[i], b.id),
        )
        records[mid] = (base, chain.kinds[i])
    return ids, records


def reference_allowed(top: str, records: dict) -> bool:
    """B may use ``top`` iff B can read every link (A owns all of them)."""
    seen: set[str] = set()
    cur = top
    while cur is not None and cur in records and cur not in seen:
        seen.add(cur)
        base, kind = records[cur]
        if kind == "private":
            return False
        cur = base
    return True


def _run_with_limit(fn):
    ex = ThreadPoolExecutor(max_workers=1)
    try:
        return ex.submit(fn).result(timeout=TIME_LIMIT)
    finally:
        ex.shutdown(wait=False)


def _request(client, method, path, headers, **kwargs):
    """Send a request; an unhandled server error counts as status 599."""

    def go():
        try:
            return client.request(method, path, headers=headers, **kwargs).status_code
        except Exception:
            return 599

    return _run_with_limit(go)


CHANNELS = {
    "openai": "/openai/chat/completions",
    "openai-bypass-filter": "/openai/chat/completions?bypass_filter=true",
    "api-chat": "/api/chat/completions",
}


def _complete(client, webui_app, channel, user, model):
    webui_app.app.state.MODELS = {}
    del CALLS[:]
    status = _request(
        client,
        "POST",
        CHANNELS[channel],
        user.headers,
        json={
            "model": model,
            "messages": [{"role": "user", "content": "hi"}],
            "stream": False,
        },
    )
    return status, list(CALLS)


# --------------------------------------------------------------------------
# Properties
# --------------------------------------------------------------------------

# Channels vulnerable today (bug 1.9). Remove an entry when task 10.4 fixes it.
XFAIL_CHANNELS = {"openai", "openai-bypass-filter", "api-chat"}


def _channel_param(channel):
    marks = []
    if channel in XFAIL_CHANNELS:
        marks.append(pytest.mark.xfail(strict=True, reason="bug 1.9: fixed by task 10.4"))
    return pytest.param(channel, marks=marks, id=channel)


@pytest.mark.parametrize("channel", [_channel_param(c) for c in CHANNELS])
def test_completion_allowed_iff_every_link_accessible(
    channel, webui_app, client, user_a, user_b, factories
):
    @settings(max_examples=100, deadline=None, phases=NO_SHRINK)
    @given(chain=chains())
    def run(chain):
        ids, records = _build(factories, user_a, user_b, chain)
        CURRENT["ids"] = ids
        CURRENT["url_idx"] = {}
        expected = reference_allowed(ids[0], records)
        status, calls = _complete(client, webui_app, channel, user_b, ids[0])
        upstream = [c for c in calls if c["method"] == "POST"]
        desc = (
            f"chain kinds={chain.kinds} terminal={chain.terminal}"
            f"->{chain.cycle_to if chain.terminal == 'cycle' else ''} "
            f"channel={channel}: status={status}, upstream_models="
            f"{[c['model'] for c in upstream]}, reference_allowed={expected}"
        )
        assert status != 599 or not expected, "server error (or hang): " + desc
        if expected:
            assert status == 200 and upstream, "accessible chain refused: " + desc
        else:
            assert upstream == [], "inaccessible chain reached the provider: " + desc
            assert status in (400, 403, 404), "not refused: " + desc

    run()


def test_model_chain_accessible_function(webui_app, user_a, user_b, factories):
    """Adapter check against ``rocket_acl.model_chain_accessible`` (task 10.1)."""
    from open_webui.models.users import Users
    from open_webui.utils import rocket_acl  # ImportError until task 10.1

    b = Users.get_user_by_id(user_b.id)

    @settings(max_examples=100, deadline=None, phases=NO_SHRINK)
    @given(chain=chains())
    def run(chain):
        ids, records = _build(factories, user_a, user_b, chain)
        got = _run_with_limit(lambda: rocket_acl.model_chain_accessible(b, ids[0]))
        assert got == reference_allowed(ids[0], records), (
            f"kinds={chain.kinds} terminal={chain.terminal}: got {got}"
        )

    run()


test_model_chain_accessible_function = pytest.mark.xfail(
    strict=True, reason="bug 1.9: rocket_acl added by task 10.1"
)(test_model_chain_accessible_function)


# ---- backend index ---------------------------------------------------------


def test_valid_backend_index_still_works(client, user_b):
    """Guard: the stubs work and an enabled, existing index is served."""
    del CALLS[:]
    assert _request(client, "GET", "/openai/models/0", user_b.headers) == 200
    assert CALLS and CALLS[0]["url"].startswith(UPSTREAM_URL)


@pytest.mark.xfail(strict=True, reason="bug 1.9: fixed by task 10.4")
def test_out_of_range_backend_index_is_refused(client, user_b, admin):
    @settings(max_examples=100, deadline=None, phases=NO_SHRINK)
    @given(
        idx=st.one_of(st.integers(2, 1000), st.integers(-1000, -1)),
        route=st.sampled_from(["models", "completion"]),
    )
    def run(idx, route):
        del CALLS[:]
        if route == "models":
            status = _request(client, "GET", f"/openai/models/{idx}", user_b.headers)
        else:
            CURRENT["ids"], CURRENT["url_idx"] = [], {BACKEND_MODEL: idx}
            status = _request(
                client,
                "POST",
                "/openai/chat/completions",
                admin.headers,
                json={"model": BACKEND_MODEL, "messages": [], "stream": False},
            )
            CURRENT["url_idx"] = {}
        assert status in (403, 404), f"idx={idx} via {route}: status {status}"
        assert CALLS == [], f"idx={idx} via {route} reached a provider: {CALLS}"

    run()


@pytest.mark.xfail(strict=True, reason="bug 1.9: fixed by task 10.4")
def test_disabled_backend_index_is_refused(client, user_b, admin):
    @settings(max_examples=100, deadline=None, phases=NO_SHRINK)
    @given(route=st.sampled_from(["models", "completion"]))
    def run(route):
        del CALLS[:]
        if route == "models":
            status = _request(client, "GET", "/openai/models/1", user_b.headers)
        else:
            CURRENT["ids"], CURRENT["url_idx"] = [], {BACKEND_MODEL: 1}
            status = _request(
                client,
                "POST",
                "/openai/chat/completions",
                admin.headers,
                json={"model": BACKEND_MODEL, "messages": [], "stream": False},
            )
            CURRENT["url_idx"] = {}
        assert status in (403, 404), f"disabled idx 1 via {route}: status {status}"
        assert CALLS == [], f"disabled idx 1 via {route} reached a provider: {CALLS}"

    run()
