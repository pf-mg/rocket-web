"""Feature: rocket-web, Property 15: Edicao da Allowed_Domains tem efeito imediato

For any sequence of Allowed_Domains edits followed by a login attempt, the
login decision reflects exactly the last list saved before the attempt, with no
restart of the process.

LIMITATION: ``open_webui`` (FastAPI, authlib, SQLAlchemy) is not installed
here, so neither module is imported. The real source is parsed with ``ast`` and
only these pieces are executed, unmodified:
  * routers/rocket_admin.py: WILDCARD, _DOMAIN_RE, _normalize and the body of
    ``set_allowed_domains`` (decorators/dependencies stripped);
  * utils/oauth.py: the allowed-domain condition of ``handle_callback``
    (the ``if`` whose test mentions OAUTH_ALLOWED_DOMAINS).
Stand-ins: ``HTTPException``, the form object, and a config object that models
``AppConfig``/``PersistentConfig`` sharing (the router writes through
``app.state.config``; the OAuth callback reads ``auth_manager_config``; both
wrap the same PersistentConfig instance). That sharing is verified by reading
config.py/main.py/oauth.py, not by this test. The Svelte admin field and real
persistence are not exercised.

**Validates: Requirements 13.3**
"""
import ast
import asyncio
import re
from pathlib import Path
from types import SimpleNamespace

from hypothesis import given, settings, strategies as st

BACKEND = Path(__file__).resolve().parents[2] / "backend" / "open_webui"


class _HTTPException(Exception):
    def __init__(self, status_code, detail=None):
        self.status_code, self.detail = status_code, detail


class _Form:
    def __init__(self, domains):
        self.domains = domains


class _Cell:  # stands in for PersistentConfig
    def __init__(self, value):
        self.value = value


class _Config:  # stands in for AppConfig: setattr updates the shared cell
    def __init__(self, state):
        object.__setattr__(self, "_state", state)

    def __setattr__(self, k, v):
        if isinstance(v, _Cell):
            self._state[k] = v
        else:
            self._state[k].value = v

    def __getattr__(self, k):
        return self._state[k].value


def _load_admin():
    tree = ast.parse((BACKEND / "routers" / "rocket_admin.py").read_text(encoding="utf-8"))
    keep = []
    for n in tree.body:
        if isinstance(n, ast.Assign) and n.targets[0].id in ("WILDCARD", "_DOMAIN_RE"):
            keep.append(n)
        elif isinstance(n, ast.FunctionDef) and n.name == "_normalize":
            keep.append(n)
        elif isinstance(n, ast.AsyncFunctionDef) and n.name == "set_allowed_domains":
            n.decorator_list = []
            for a in n.args.defaults + n.args.kw_defaults:
                pass
            n.args.defaults = [ast.Constant(None)] * len(n.args.defaults)
            keep.append(n)
    mod = ast.Module(body=keep, type_ignores=[])
    ns = {"re": re, "List": list, "HTTPException": _HTTPException}
    exec(compile(ast.fix_missing_locations(mod), "rocket_admin(extract)", "exec"), ns)
    assert "set_allowed_domains" in ns and "_normalize" in ns
    return ns


def _load_domain_check():
    tree = ast.parse((BACKEND / "utils" / "oauth.py").read_text(encoding="utf-8"))
    tests = [
        n.test
        for n in ast.walk(tree)
        if isinstance(n, ast.If) and "OAUTH_ALLOWED_DOMAINS" in ast.unparse(n.test)
    ]
    assert len(tests) == 1, "expected exactly one allowed-domains condition"
    src = f"def rejected(auth_manager_config, email):\n    return {ast.unparse(tests[0])}\n"
    ns = {}
    exec(src, ns)
    return ns["rejected"]


ADMIN = _load_admin()
REJECTED = _load_domain_check()


def _login_allowed(auth_manager_config, email: str) -> bool:
    return not REJECTED(auth_manager_config, email.lower())


def _put(request, domains):
    return asyncio.run(ADMIN["set_allowed_domains"](request, _Form(domains), None))


label = st.from_regex(r"[a-z][a-z0-9]{0,8}", fullmatch=True)
domain = st.builds(lambda a, b: f"{a}.{b}", label, st.sampled_from(["com", "org", "io", "com.br"]))
edit = st.lists(domain, max_size=4)  # empty list = "no restriction"
emails = st.builds(lambda u, d: f"{u}@{d}", label, domain)


@settings(max_examples=100, deadline=None)
@given(edits=st.lists(edit, min_size=1, max_size=5), probes=st.lists(emails, min_size=1, max_size=6))
def test_login_decision_follows_last_saved_list(edits, probes):
    cell = _Cell(["*"])  # initial state: no restriction
    state = {"OAUTH_ALLOWED_DOMAINS": cell}
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(config=_Config(state))))
    auth_manager_config = _Config(state)  # same PersistentConfig, separate holder

    for domains in edits:
        _put(request, domains)
        last = {d.lower() for d in domains}
        for email in probes + [f"x@{d}" for d in domains]:
            expected = (not last) or email.split("@")[-1] in last
            assert _login_allowed(auth_manager_config, email) == expected


def test_edit_takes_effect_without_restart_example():
    state = {"OAUTH_ALLOWED_DOMAINS": _Cell(["*"])}
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(config=_Config(state))))
    cfg = _Config(state)
    assert _login_allowed(cfg, "a@outro.example")
    _put(request, ["empresa.example"])
    assert _login_allowed(cfg, "A@Empresa.example")
    assert not _login_allowed(cfg, "a@outro.example")
    _put(request, [])
    assert _login_allowed(cfg, "a@outro.example")
