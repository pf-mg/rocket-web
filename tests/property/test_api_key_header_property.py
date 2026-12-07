"""Property 8: ``x-api-key`` and ``Authorization`` are equivalent (exploration).

Bug 1.10 (GHSA-57q6-fvp4-pqmm): an API key must be handled the same way
whether it arrives in ``Authorization: Bearer <key>`` or in ``x-api-key``,
including the endpoint restrictions (``ENABLE_API_KEY_ENDPOINT_RESTRICTIONS``
and ``API_KEY_ALLOWED_ENDPOINTS``) and the ``ENABLE_API_KEY`` switch.

What the current code does (v0.6.5 base): ``get_current_user`` in
``open_webui/utils/auth.py`` reads only the bearer credential (and the
``token`` cookie). ``x-api-key`` is never read, so a request carrying only
that header is always unauthenticated (403 "Not authenticated"), while the
same key in ``Authorization`` is accepted on allowed endpoints. The two
channels therefore differ. The design fix (task 11.1) reads both headers
through one function with the same restrictions.

Per example: random endpoint, random key (valid key of user A, invalid
``sk-`` key, other random string, empty), random restriction config. Assert
``status(x-api-key: key) == status(Authorization: Bearer key)``. No upstream
calls are made by the chosen endpoints.

Guard test (passes today and after the fix): ``x-api-key`` never grants more
than ``Authorization`` does.

**Validates: Requirements 2.10**
"""

from __future__ import annotations

import copy
import string

import pytest
from hypothesis import Phase, given, settings, strategies as st

NO_SHRINK = (Phase.explicit, Phase.reuse, Phase.generate)

ENDPOINTS = [
    "/api/v1/auths/",
    "/api/v1/auths/api_key",
    "/api/v1/users/user/settings",
    "/api/v1/memories/",
    "/api/v1/folders/",
    "/api/v1/rocket/key-status",
    "/api/v1/prompts/",
    "/api/v1/knowledge/",
]
CONFIG_KEYS = (
    "ENABLE_API_KEY",
    "ENABLE_API_KEY_ENDPOINT_RESTRICTIONS",
    "API_KEY_ALLOWED_ENDPOINTS",
)


@pytest.fixture(scope="module")
def valid_key(webui_app, client, user_a):
    config = webui_app.app.state.config
    saved = {k: copy.deepcopy(getattr(config, k)) for k in CONFIG_KEYS}
    config.ENABLE_API_KEY = True
    config.ENABLE_API_KEY_ENDPOINT_RESTRICTIONS = False
    r = client.post("/api/v1/auths/api_key", headers=user_a.headers)
    assert r.status_code == 200, r.text
    key = r.json()["api_key"]
    assert key.startswith("sk-")
    yield key
    for k, v in saved.items():
        setattr(config, k, v)


@st.composite
def scenarios(draw, valid_key):
    endpoint = draw(st.sampled_from(ENDPOINTS))
    key = draw(
        st.one_of(
            st.just(valid_key),
            st.just(valid_key),
            st.builds(lambda s: "sk-" + s, st.text(string.hexdigits, min_size=1, max_size=32)),
            st.text(string.ascii_letters + string.digits + "-_.", min_size=1, max_size=40),
            st.just(""),
        )
    )
    enable_api_key = draw(st.booleans())
    restrict = draw(st.booleans())
    allowed = draw(st.lists(st.sampled_from(ENDPOINTS + ["/api/v1/other"]), max_size=4))
    return endpoint, key, enable_api_key, restrict, ",".join(allowed)


def _apply(webui_app, enable_api_key, restrict, allowed):
    config = webui_app.app.state.config
    config.ENABLE_API_KEY = enable_api_key
    config.ENABLE_API_KEY_ENDPOINT_RESTRICTIONS = restrict
    config.API_KEY_ALLOWED_ENDPOINTS = allowed


def _statuses(client, endpoint, key):
    # GET /api/v1/auths/ sets a session cookie; keep requests cookie-free.
    client.cookies.clear()
    via_auth = client.get(endpoint, headers={"Authorization": f"Bearer {key}"}).status_code
    client.cookies.clear()
    via_x = client.get(endpoint, headers={"x-api-key": key}).status_code
    client.cookies.clear()
    return via_auth, via_x


def test_authorization_wins_when_both_headers_present(webui_app, client, valid_key):
    """Precedence: with both headers, ``Authorization`` decides; x-api-key is ignored."""
    _apply(webui_app, True, False, "")
    client.cookies.clear()
    good_auth = client.get(
        "/api/v1/rocket/key-status",
        headers={"Authorization": f"Bearer {valid_key}", "x-api-key": "sk-invalid"},
    )
    assert good_auth.status_code == 200
    bad_auth = client.get(
        "/api/v1/rocket/key-status",
        headers={"Authorization": "Bearer sk-invalid", "x-api-key": valid_key},
    )
    assert bad_auth.status_code == 401
    client.cookies.clear()


def test_x_api_key_equivalent_to_authorization(webui_app, client, valid_key):
    @settings(max_examples=100, deadline=None, phases=NO_SHRINK)
    @given(data=st.data())
    def run(data):
        endpoint, key, enable, restrict, allowed = data.draw(scenarios(valid_key))
        _apply(webui_app, enable, restrict, allowed)
        via_auth, via_x = _statuses(client, endpoint, key)
        assert via_x == via_auth, (
            f"{endpoint} key={'<valid>' if key == valid_key else repr(key)} "
            f"enable_api_key={enable} restrictions={restrict} allowed={allowed!r}: "
            f"Authorization -> {via_auth}, x-api-key -> {via_x}"
        )

    run()


def test_x_api_key_never_grants_more_than_authorization(webui_app, client, valid_key):
    """Guard: no bypass of the restrictions through ``x-api-key``."""

    @settings(max_examples=100, deadline=None, phases=NO_SHRINK)
    @given(data=st.data())
    def run(data):
        endpoint, key, enable, restrict, allowed = data.draw(scenarios(valid_key))
        _apply(webui_app, enable, restrict, allowed)
        via_auth, via_x = _statuses(client, endpoint, key)
        if via_x < 300:
            assert via_auth < 300, (
                f"{endpoint}: x-api-key accepted ({via_x}) but Authorization refused "
                f"({via_auth}); restrictions={restrict} allowed={allowed!r}"
            )

    run()
