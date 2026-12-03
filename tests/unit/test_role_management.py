"""Role decision comes from the identity provider when role management is on.

Runs the real ``OAuthManager.get_user_role`` (extracted with ``ast``) against
stand-ins, because the backend dependencies are not installed here.
"""
import ast
import logging
import textwrap
from pathlib import Path
from types import SimpleNamespace

OAUTH_PY = Path(__file__).resolve().parents[2] / "backend" / "open_webui" / "utils" / "oauth.py"


def _load(num_users, role_management):
    tree = ast.parse(OAUTH_PY.read_text(encoding="utf-8"))
    func = next(
        n
        for c in ast.walk(tree)
        if isinstance(c, ast.ClassDef) and c.name == "OAuthManager"
        for n in c.body
        if isinstance(n, ast.FunctionDef) and n.name == "get_user_role"
    )
    module = ast.Module(body=[func], type_ignores=[])
    cfg = SimpleNamespace(
        ENABLE_OAUTH_ROLE_MANAGEMENT=role_management,
        OAUTH_ROLES_CLAIM="roles",
        OAUTH_ALLOWED_ROLES=["rocket-user", "rocket-admin"],
        OAUTH_ADMIN_ROLES=["rocket-admin"],
        DEFAULT_USER_ROLE="pending",
    )
    ns = {
        "auth_manager_config": cfg,
        "Users": SimpleNamespace(get_num_users=lambda: num_users),
        "log": logging.getLogger("test"),
    }
    exec(compile(ast.fix_missing_locations(module), str(OAUTH_PY), "exec"), ns)
    return ns["get_user_role"]


def _role(num_users, role_management, user, roles):
    fn = _load(num_users, role_management)
    return fn(None, user, {"roles": roles})


def test_first_user_is_not_admin_when_role_management_on():
    assert _role(0, True, None, ["rocket-user"]) == "user"


def test_only_user_is_not_promoted_when_role_management_on():
    assert _role(1, True, SimpleNamespace(role="user"), ["rocket-user"]) == "user"


def test_admin_role_in_claim_gives_admin_regardless_of_order():
    assert _role(0, True, None, ["rocket-admin"]) == "admin"
    assert _role(5, True, None, ["rocket-admin"]) == "admin"


def test_no_matching_role_stays_pending():
    assert _role(3, True, None, []) == "pending"
    assert _role(0, True, None, ["other"]) == "pending"


def test_legacy_first_user_rule_unchanged_when_role_management_off():
    assert _role(0, False, None, []) == "admin"