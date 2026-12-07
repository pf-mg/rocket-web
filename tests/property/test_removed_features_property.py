"""Property 1: removed features do not exist (bug condition exploration).

Bug 1.5: channels, tools/functions, code execution, Ollama, direct
connections and LDAP are still mounted. Every path under their prefixes must
answer 404, for any HTTP method, with or without authentication, and even when
the config flags that would enable the features are on.

This test is EXPECTED TO FAIL on the current code (xfail strict). Tasks 6/7
remove the routers and the marker below.

Flags are set per example through ``app.state.config`` (the real runtime
switch the routers read) and restored afterwards.

**Validates: Requirements 2.5**
"""

import pytest
from hypothesis import given, settings, strategies as st

REMOVED_PREFIXES = [
    "/api/v1/channels",
    "/api/v1/tools",
    "/api/v1/functions",
    "/ollama",
    "/api/v1/utils/code/execute",
    "/api/v1/configs/code_execution",
    "/api/v1/configs/direct_connections",
    "/api/v1/auths/ldap",
    "/api/v1/auths/admin/config/ldap",
]

FLAGS = [
    "ENABLE_CHANNELS",
    "ENABLE_OLLAMA_API",
    "ENABLE_CODE_EXECUTION",
    "ENABLE_DIRECT_CONNECTIONS",
    "ENABLE_LDAP",
]

METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE"]

_segment = st.text(
    alphabet="abcdefghijklmnopqrstuvwxyz0123456789-_", min_size=1, max_size=12
)
suffixes = st.lists(_segment, max_size=3).map(
    lambda parts: "".join("/" + p for p in parts)
)
# Fixed well-known suffixes seen in the real routers, besides random ones.
known_suffixes = st.sampled_from(
    ["", "/", "/create", "/list", "/export", "/id/abc", "/config", "/update"]
)


@pytest.mark.xfail(strict=True, reason="bug 1.5: fixed by tasks 6-7")
@settings(max_examples=100, deadline=None)
@given(
    prefix=st.sampled_from(REMOVED_PREFIXES),
    suffix=st.one_of(suffixes, known_suffixes),
    method=st.sampled_from(METHODS),
    who=st.sampled_from(["anon", "user", "admin"]),
    flags=st.fixed_dictionaries({name: st.booleans() for name in FLAGS}),
)
def test_removed_feature_paths_return_404(
    webui_app, client, user_a, admin, prefix, suffix, method, who, flags
):
    config = webui_app.app.state.config
    # Flags of already removed features no longer exist in the config.
    present = [name for name in FLAGS if hasattr(config, name)]
    original = {name: getattr(config, name) for name in present}
    headers = {"anon": {}, "user": user_a.headers, "admin": admin.headers}[who]
    try:
        for name, value in flags.items():
            if name in original:
                setattr(config, name, value)
        kwargs = {"json": {}} if method in ("POST", "PUT", "PATCH") else {}
        response = client.request(
            method, prefix + suffix, headers=headers, **kwargs
        )
    finally:
        for name, value in original.items():
            setattr(config, name, value)
    assert response.status_code == 404, (
        f"{method} {prefix + suffix} as {who} with {flags} "
        f"-> {response.status_code}"
    )
