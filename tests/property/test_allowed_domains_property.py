"""Property 14: Allowed_Domains decides access by the empty/non-empty rule.

Feature: rocket-web, Property 14: an empty Allowed_Domains list is normalized to
["*"] (no restriction); a non-empty list admits only e-mails whose domain is listed.

**Validates: Requirements 13.4, 13.5, 13.6**

Environment limitation: ``open_webui`` (fastapi, authlib, ...) is not imported. The
real source is extracted with ``ast`` and executed unchanged:
  * ``rocket_admin.py``: ``WILDCARD``, ``_DOMAIN_RE``, ``_to_public``, ``_normalize``
    and the whole ``set_allowed_domains`` handler (decorator removed), run against a
    fake ``request`` that stores the assigned config value.
  * ``oauth.py``: the ``if`` statement of ``OAuthManager.handle_callback`` that
    checks ``OAUTH_ALLOWED_DOMAINS`` against the e-mail domain.
Stand-ins: HTTPException, Depends, ERROR_MESSAGES, logger and the config object.
Not covered: FastAPI routing/validation, PersistentConfig persistence, and the rest
of the OAuth callback.
"""
import ast
import asyncio
import re
from pathlib import Path
from typing import List

from hypothesis import given, settings, strategies as st

WEB = Path(__file__).resolve().parents[2]
ADMIN_PY = WEB / "backend" / "open_webui" / "routers" / "rocket_admin.py"
OAUTH_PY = WEB / "backend" / "open_webui" / "utils" / "oauth.py"


class FakeHTTPException(Exception):
    def __init__(self, status_code, detail=None):
        self.status_code, self.detail = status_code, detail


class _Cfg:
    pass


class _Req:
    def __init__(self, stored):
        self.app = _Cfg()
        self.app.state = _Cfg()
        self.app.state.config = _Cfg()
        self.app.state.config.OAUTH_ALLOWED_DOMAINS = stored


class _Form:
    def __init__(self, domains):
        self.domains = domains


def _load_admin():
    src = ADMIN_PY.read_text(encoding="utf-8")
    tree = ast.parse(src)
    keep = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id in ("WILDCARD", "_DOMAIN_RE")
            for t in node.targets
        ):
            keep.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name in ("_to_public", "_normalize"):
            keep.append(node)
        elif isinstance(node, ast.AsyncFunctionDef) and node.name == "set_allowed_domains":
            node.decorator_list = []
            keep.append(node)
    assert len(keep) == 5, "expected symbols not found in rocket_admin.py"
    mod = ast.Module(body=keep, type_ignores=[])
    ns = {
        "re": re,
        "List": List,
        "HTTPException": FakeHTTPException,
        "Depends": lambda f=None: None,
        "get_admin_user": None,
        "Request": object,
        "AllowedDomainsForm": _Form,
    }
    exec(compile(ast.fix_missing_locations(mod), str(ADMIN_PY), "exec"), ns)
    return ns


def _load_oauth_check():
    tree = ast.parse(OAUTH_PY.read_text(encoding="utf-8"))
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.If) and "OAUTH_ALLOWED_DOMAINS" in ast.unparse(node.test):
            found.append(node)
    assert len(found) == 1, "domain check not found in oauth.py"
    func = ast.FunctionDef(
        name="check",
        args=ast.arguments(
            posonlyargs=[],
            args=[ast.arg(a) for a in ("email", "auth_manager_config", "log", "user_data")],
            kwonlyargs=[], kw_defaults=[], defaults=[],
        ),
        body=[found[0]],
        decorator_list=[],
    )
    ns = {
        "HTTPException": FakeHTTPException,
        "ERROR_MESSAGES": type("E", (), {"INVALID_CRED": "invalid"}),
    }
    mod = ast.Module(body=[func], type_ignores=[])
    exec(compile(ast.fix_missing_locations(mod), str(OAUTH_PY), "exec"), ns)
    return ns["check"]


ADMIN = _load_admin()
CHECK = _load_oauth_check()


class _Log:
    def warning(self, *a, **k):
        pass


def admits(stored, email):
    cfg = _Cfg()
    cfg.OAUTH_ALLOWED_DOMAINS = stored
    try:
        CHECK(email.lower(), cfg, _Log(), {})
        return True
    except FakeHTTPException as e:
        assert e.status_code == 400
        return False


def save(domains, stored_before=("old.com",)):
    req = _Req(list(stored_before))
    result = asyncio.run(ADMIN["set_allowed_domains"](req, _Form(domains)))
    return req.app.state.config.OAUTH_ALLOWED_DOMAINS, result


label = st.from_regex(r"[a-z0-9]([a-z0-9-]{0,10}[a-z0-9])?", fullmatch=True)
domain = st.builds(lambda l, t: f"{l}.{t}", label, st.from_regex(r"[a-z]{2,6}", fullmatch=True))
local = st.from_regex(r"[a-z0-9._+-]{1,15}", fullmatch=True)
blank = st.sampled_from(["", " ", "  ", "\t"])


@settings(max_examples=100, deadline=None)
@given(
    padding=st.lists(blank, max_size=4),
    users=st.lists(st.tuples(local, domain), min_size=1, max_size=5),
)
def test_empty_list_stores_wildcard_and_admits_everyone(padding, users):
    stored, result = save(padding)
    assert stored == ["*"]
    assert result == {"domains": []}
    assert ADMIN["_to_public"](stored) == []
    for lp, d in users:
        assert admits(stored, f"{lp}@{d}")


@settings(max_examples=150, deadline=None)
@given(
    listed=st.lists(domain, min_size=1, max_size=5, unique=True),
    others=st.lists(domain, min_size=1, max_size=5),
    lp=local,
)
def test_non_empty_list_admits_only_listed_domains(listed, others, lp):
    stored, result = save(listed)
    assert stored == listed and "*" not in stored
    assert result == {"domains": listed}
    assert ADMIN["_to_public"](stored) == listed
    for d in listed:
        assert admits(stored, f"{lp}@{d}")
        assert admits(stored, f"{lp.upper()}@{d.upper()}")  # callback lowercases
    for d in others:
        if d not in listed:
            assert not admits(stored, f"{lp}@{d}")


@settings(max_examples=100, deadline=None)
@given(listed=st.lists(domain, min_size=1, max_size=4, unique=True), lp=local)
def test_round_trip_empty_then_non_empty_changes_access(listed, lp):
    stored, _ = save([])
    assert admits(stored, f"{lp}@outside-domain.example")
    stored, _ = save(listed)
    assert not admits(stored, f"{lp}@outside-domain.example")
