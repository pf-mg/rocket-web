"""Testes das Own_Fix da tarefa 9.2 (Requisito 9.3, 9.4).

Sem dependências do backend: `rocket_security.py` só usa a biblioteca padrão e
é carregado direto do arquivo. A ligação nos módulos do backend é conferida por
inspeção da AST (a rota realmente chama a função corrigida, antes do bind etc.).
"""

import ast
import asyncio
import importlib.util
import pathlib

import pytest

BACKEND = pathlib.Path(__file__).resolve().parents[2] / "backend" / "open_webui"

_spec = importlib.util.spec_from_file_location(
    "rocket_security", BACKEND / "utils" / "rocket_security.py"
)
rs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rs)


def _tree(rel):
    return ast.parse((BACKEND / rel).read_text(encoding="utf-8"))


def _func(tree, name):
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name:
            return n
    raise AssertionError(f"{name} não encontrada")


def _calls(node):
    out = []
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            f = n.func
            out.append(f.id if isinstance(f, ast.Name) else getattr(f, "attr", ""))
    return out


# ---- GHSA-2r4p-jpmg-48f4 (crítica): LDAP com senha vazia ------------------
@pytest.mark.parametrize("pw", ["", None, 123, "a\x00b", b"x"])
def test_ldap_rejects_unusable_passwords(pw):
    assert rs.is_acceptable_ldap_password(pw) is False


@pytest.mark.parametrize("pw", ["x", "  ", "s3nha!"])
def test_ldap_accepts_nonempty_passwords(pw):
    assert rs.is_acceptable_ldap_password(pw) is True


def test_ldap_route_checks_password_before_any_bind():
    fn = _func(_tree("routers/auths.py"), "ldap_auth")
    guard = None
    first_bind = None
    for n in ast.walk(fn):
        if isinstance(n, ast.Call):
            name = n.func.id if isinstance(n.func, ast.Name) else getattr(n.func, "attr", "")
            if name == "is_acceptable_ldap_password":
                guard = n.lineno if guard is None else min(guard, n.lineno)
            if name in ("Connection", "bind"):
                first_bind = n.lineno if first_bind is None else min(first_bind, n.lineno)
    assert guard is not None, "ldap_auth não chama is_acceptable_ldap_password"
    assert guard < first_bind


# ---- SSRF: GHSA-4v7r, 8w7q, 34r3 ------------------------------------------
@pytest.mark.parametrize(
    "ip",
    [
        "127.0.0.1", "10.0.0.5", "192.168.1.1", "172.16.0.1", "169.254.169.254",
        "100.64.0.1", "0.0.0.0", "168.63.129.16", "::1", "fe80::1", "fc00::1",
        "::ffff:127.0.0.1", "::ffff:10.0.0.1", "64:ff9b::7f00:1", "64:ff9b::a9fe:a9fe",
        "224.0.0.1", "nao-e-ip",
    ],
)
def test_non_public_addresses_are_blocked(ip):
    assert rs.is_blocked_ip(ip) is True


@pytest.mark.parametrize("ip", ["8.8.8.8", "1.1.1.1", "2606:4700:4700::1111"])
def test_public_addresses_are_allowed(ip):
    assert rs.is_blocked_ip(ip) is False


def test_validate_public_url_rejects_if_any_address_is_private():
    resolver = lambda h: ["8.8.8.8", "10.0.0.1"]
    with pytest.raises(ValueError):
        rs.validate_public_url("https://exemplo.test/x", resolver)


def test_validate_public_url_scheme_and_credentials():
    ok = lambda h: ["8.8.8.8"]
    assert rs.validate_public_url("https://exemplo.test/", ok)
    for bad in ["file:///etc/passwd", "ftp://exemplo.test/", "gopher://x/", "https://u:p@exemplo.test/", "https:///x", ""]:
        with pytest.raises(ValueError):
            rs.validate_public_url(bad, ok)


def test_validate_public_url_unresolvable_host_is_rejected():
    def boom(h):
        raise OSError("nope")
    with pytest.raises(ValueError):
        rs.validate_public_url("https://exemplo.test/", boom)


def test_web_loader_validate_url_uses_shared_validator():
    fn = _func(_tree("retrieval/web/utils.py"), "validate_url")
    assert "validate_public_url" in _calls(fn)


# ---- Redirecionamento: GHSA-226f-f24g-524w --------------------------------
def _validator(resolution):
    return lambda url: rs.validate_public_url(url, lambda h: resolution[h])


def test_redirect_to_internal_host_is_refused_and_never_fetched():
    seen = []

    async def fetch(url):
        seen.append(url)
        return 302, "http://interno.test/admin", None

    res = {"cdn.test": ["8.8.8.8"], "interno.test": ["10.0.0.9"]}
    with pytest.raises(ValueError):
        asyncio.run(rs.fetch_with_validated_redirects("https://cdn.test/a.png", fetch, _validator(res)))
    assert seen == ["https://cdn.test/a.png"]


def test_relative_redirect_to_public_host_is_followed():
    async def fetch(url):
        if url.endswith("/a"):
            return 301, "/b.png", None
        return 200, None, b"corpo"

    res = {"cdn.test": ["8.8.8.8"]}
    got = asyncio.run(rs.fetch_with_validated_redirects("https://cdn.test/a", fetch, _validator(res)))
    assert got == b"corpo"


def test_redirect_loop_is_bounded():
    async def fetch(url):
        return 302, url, None

    res = {"cdn.test": ["8.8.8.8"]}
    with pytest.raises(ValueError):
        asyncio.run(rs.fetch_with_validated_redirects("https://cdn.test/a", fetch, _validator(res)))


def test_non_2xx_returns_none():
    async def fetch(url):
        return 404, None, None

    res = {"cdn.test": ["8.8.8.8"]}
    assert asyncio.run(rs.fetch_with_validated_redirects("https://cdn.test/a", fetch, _validator(res))) is None


# ---- SVG / data URI: GHSA-3wgj-c2hg-vm6q ----------------------------------
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 16
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 16
GIF = b"GIF89a" + b"\x00" * 16
WEBP = b"RIFF\x00\x00\x00\x00WEBPVP8 "


@pytest.mark.parametrize("data,mime", [(PNG, "image/png"), (JPG, "image/jpeg"), (GIF, "image/gif"), (WEBP, "image/webp")])
def test_raster_images_become_data_uri_by_content(data, mime):
    assert rs.picture_data_uri(data).startswith(f"data:{mime};base64,")


@pytest.mark.parametrize(
    "data",
    [
        b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
        b"<?xml version='1.0'?><svg onload='x()'/>",
        b"<html><script>1</script></html>",
        b"",
        None,
        b"\x00" * (rs.MAX_PICTURE_BYTES + 1),
        PNG + b"\x00" * rs.MAX_PICTURE_BYTES,
    ],
    ids=["svg-script", "svg-onload", "html", "empty", "none", "oversized-zeros", "oversized-png"],
)
def test_svg_html_empty_and_oversized_are_rejected(data):
    assert rs.picture_data_uri(data) is None


def test_oauth_callback_uses_fixed_picture_pipeline():
    fn = _func(_tree("utils/oauth.py"), "handle_callback")
    calls = _calls(fn)
    assert "fetch_with_validated_redirects" in calls and "picture_data_uri" in calls
    assert "guess_type" not in calls  # tipo não vem mais da extensão da URL
    src = ast.unparse(fn)
    assert "allow_redirects=False" in src


# ---- GHSA-8jjp-r2w2-4v22: dono da tarefa ----------------------------------
def test_task_access_owner_admin_and_unknown():
    owners = {"t1": "u1"}
    assert rs.task_access_allowed(owners, "t1", "u1", "user")
    assert not rs.task_access_allowed(owners, "t1", "u2", "user")
    assert rs.task_access_allowed(owners, "t1", "u2", "admin")
    assert not rs.task_access_allowed(owners, "orfa", "u1", "user")
    assert rs.task_access_allowed(owners, "orfa", "adm", "admin")


def test_tasks_visible_only_own():
    owners = {"a": "u1", "b": "u2", "c": "u1"}
    assert rs.tasks_visible_to(owners, ["a", "b", "c", "x"], "u1", "user") == ["a", "c"]
    assert rs.tasks_visible_to(owners, ["a", "b"], "adm", "admin") == ["a", "b"]


def test_stop_and_list_endpoints_enforce_ownership():
    tree = _tree("main.py")
    assert "task_access_allowed" in _calls(_func(tree, "stop_task_endpoint"))
    assert "tasks_visible_to" in _calls(_func(tree, "list_tasks_endpoint"))


def test_chat_task_creation_records_owner():
    tree = _tree("utils/middleware.py")
    found = False
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "create_task":
            found |= any(k.arg == "user_id" for k in n.keywords)
    assert found


# --- GHSA-j3fw-wc48-29g3: pipelines upload path traversal (write and delete) --

@pytest.mark.parametrize("name", ["ok.py", "my_pipe-1.2.py", "A.py"])
def test_pipeline_upload_filename_accepts_plain_names(name):
    assert rs.safe_upload_filename(name) == name


@pytest.mark.parametrize("name", [
    None, "", "x.txt", ".py", "../x.py", "../../etc/x.py", "a/b.py", "a\\b.py",
    "C:\\x.py", "/abs/x.py", "x.py\x00.txt", "..py", "-x.py", "x" * 200 + ".py",
])
def test_pipeline_upload_filename_rejects_paths(name):
    assert rs.safe_upload_filename(name) is None


def test_path_inside(tmp_path):
    base = str(tmp_path)
    assert rs.path_inside(base, str(tmp_path / "a.py"))
    assert not rs.path_inside(base, str(tmp_path / ".." / "a.py"))
    assert not rs.path_inside(base, base)


@pytest.mark.parametrize("value,expected", [
    ("abc", "abc"), ("a b", "a%20b"), ("../admin", "..%2Fadmin"), ("a/b", "a%2Fb"),
    ("", None), (".", None), ("..", None), (None, None),
])
def test_safe_path_segment(value, expected):
    assert rs.safe_path_segment(value) == expected


@pytest.mark.parametrize("value,size,expected", [
    (0, 2, 0), (1, 2, 1), (2, 2, None), (-1, 2, None), (None, 2, None), (True, 2, None), ("0", 2, None),
])
def test_connection_index(value, size, expected):
    assert rs.connection_index(value, size) == expected


def test_pipelines_routes_use_the_checks():
    tree = _tree("routers/pipelines.py")
    upload = _func(tree, "upload_pipeline")
    calls = _calls(upload)
    assert "safe_upload_filename" in calls and "path_inside" in calls
    src = (BACKEND / "routers" / "pipelines.py").read_text(encoding="utf-8")
    router_part = src.split("@router.", 1)[1]
    assert "url = request.app.state.config.OPENAI_API_BASE_URLS[urlIdx]" not in router_part
    assert 'f"{url}/{pipeline_id}/' not in src
    assert router_part.count("timeout=PIPELINES_TIMEOUT") >= 7
