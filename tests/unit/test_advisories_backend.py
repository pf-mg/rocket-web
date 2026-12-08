"""Example tests per open advisory that Properties 1-10 do not fully cover (task 2.11, backend).

Each ``test_ghsa_<id>_*`` is the regression test of one advisory fixed or
removed by the spec rocket-web-hardening (they failed before the fix and now
pass). The ``guard`` tests cover code paths that do not exist, or were not
exploitable, in v0.6.5 and keep them that way.

**Validates: Requirements 2.6, 2.8, 2.9, 2.10, 2.11**
"""

from __future__ import annotations

import asyncio
import io
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

import pytest

def _set_config_attr(monkeypatch, config, name, value):
    """Set a dynamic AppConfig attribute and restore it at teardown.

    pytest 9 resolves monkeypatch.setattr targets statically, so AppConfig's
    and Starlette State dynamic attributes look missing and teardown would delattr them.
    """
    old = getattr(config, name)
    setattr(config, name, value)
    _RESTORE.append((config, name, old))


_RESTORE: list = []


@pytest.fixture(autouse=True)
def _restore_config_attrs():
    yield
    while _RESTORE:
        config, name, old = _RESTORE.pop()
        setattr(config, name, old)

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"


def _unauthenticated_client(webui_app):
    from fastapi.testclient import TestClient

    # No lifespan, no cookies, and server errors become 500 responses.
    return TestClient(webui_app.app, raise_server_exceptions=False)


# ---------------------------------------------------------------- GHSA-7rw5
def test_ghsa_7rw5_login_form_disabled_answers_403_for_any_account(webui_app, client):
    """GHSA-7rw5-9f7q-xj36: with ENABLE_LOGIN_FORM=false signin is 403 at once, for known and unknown accounts."""
    from fixtures.webui_app import create_user

    cfg = webui_app.app.state.config
    saved = cfg.ENABLE_LOGIN_FORM
    cfg.ENABLE_LOGIN_FORM = False
    try:
        existing = create_user("nologin")
        for email in (existing.email, f"nobody-{uuid.uuid4().hex[:6]}@example.test"):
            t0 = time.perf_counter()
            r = client.post(
                "/api/v1/auths/signin", json={"email": email, "password": "x"}
            )
            assert r.status_code == 403, r.text
            assert time.perf_counter() - t0 < 0.15  # no bcrypt round
    finally:
        cfg.ENABLE_LOGIN_FORM = saved


def test_ghsa_7rw5_login_time_independent_of_account_existence(webui_app, client):
    """GHSA-7rw5-9f7q-xj36: login timing reveals whether an account exists.

    50 attempts for an existing account with a wrong password and 50 for an
    unknown account. The medians must differ by less than 20 %. Today the
    unknown account skips the password hash and answers much faster.
    """
    from fixtures.webui_app import create_user

    cfg = webui_app.app.state.config
    saved = cfg.ENABLE_LOGIN_FORM
    cfg.ENABLE_LOGIN_FORM = True
    try:
        existing = create_user("timing")

        def attempt(email: str) -> float:
            t0 = time.perf_counter()
            r = client.post(
                "/api/v1/auths/signin",
                json={"email": email, "password": "definitely-wrong-password"},
            )
            dt = time.perf_counter() - t0
            assert r.status_code in (400, 401, 403), r.text
            return dt

        attempt(existing.email)  # warm-up
        known, unknown = [], []
        for i in range(50):  # interleaved to cancel machine drift
            known.append(attempt(existing.email))
            unknown.append(attempt(f"nobody-{i}-{uuid.uuid4().hex[:6]}@example.test"))
        m_known, m_unknown = statistics.median(known), statistics.median(unknown)
        diff = abs(m_known - m_unknown) / max(m_known, m_unknown)
        assert diff < 0.20, (
            f"median existing={m_known * 1000:.1f} ms, unknown={m_unknown * 1000:.1f} ms "
            f"({diff:.0%} apart)"
        )
    finally:
        cfg.ENABLE_LOGIN_FORM = saved


# ---------------------------------------------------------------- GHSA-h3ww
_RACE_SCRIPT = r"""
import asyncio, json, sys, threading, time
from types import SimpleNamespace
sys.path.insert(0, sys.argv[1])
import open_webui.utils.oauth as oauth_mod
from starlette.responses import Response

N = int(sys.argv[2])
oauth_mod.auth_manager_config = SimpleNamespace(
    DEFAULT_USER_ROLE="user", ENABLE_OAUTH_SIGNUP=True, ENABLE_OAUTH_ROLE_MANAGEMENT=(sys.argv[3] == "1"),
    ENABLE_OAUTH_GROUP_MANAGEMENT=False, OAUTH_MERGE_ACCOUNTS_BY_EMAIL=False,
    OAUTH_ALLOWED_DOMAINS=["*"], OAUTH_EMAIL_CLAIM="email", OAUTH_USERNAME_CLAIM="name",
    OAUTH_PICTURE_CLAIM="", OAUTH_ROLES_CLAIM="roles", OAUTH_ALLOWED_ROLES=["rocket-user", "rocket-admin"],
    OAUTH_ADMIN_ROLES=["rocket-admin"], OAUTH_GROUPS_CLAIM="", WEBHOOK_URL=None, JWT_EXPIRES_IN="-1",
)
oauth_mod.OAUTH_PROVIDERS["oidc"] = {}

# argv[4] == "1": drop the in-process lock, so only the database advisory lock serialises.
if len(sys.argv) > 4 and sys.argv[4] == "1":
    import contextlib, open_webui.utils.rocket_first_user_lock as lock_mod
    lock_mod._PROCESS_LOCK = contextlib.nullcontext()

# Widen the window between "count users" and "insert user" so that the race is deterministic.
_orig = oauth_mod.Auths.insert_new_auth
def _slow(*a, **k):
    time.sleep(0.3)
    return _orig(*a, **k)
oauth_mod.Auths.insert_new_auth = _slow

class Client:
    async def authorize_access_token(self, request):
        n = request.n
        return {"userinfo": {"sub": f"sub-{n}", "email": f"user{n}@example.test", "name": f"U{n}", "roles": ["rocket-admin" if n == 3 else "rocket-user"]}, "id_token": "x"}

mgr = oauth_mod.OAuthManager.__new__(oauth_mod.OAuthManager)
mgr.get_client = lambda provider: Client()

barrier = threading.Barrier(N)
errors = []
def run(n):
    req = SimpleNamespace(n=n, base_url="http://localhost/", app=SimpleNamespace(
        state=SimpleNamespace(config=SimpleNamespace(USER_PERMISSIONS={}))))
    barrier.wait()
    try:
        asyncio.run(mgr.handle_callback(req, "oidc", Response()))
    except Exception as e:
        errors.append(repr(e))

threads = [threading.Thread(target=run, args=(i,)) for i in range(N)]
[t.start() for t in threads]; [t.join() for t in threads]

from open_webui.internal.db import get_db
from open_webui.models.users import User
with get_db() as db:
    roles = [u.role for u in db.query(User).all()]
    admin_emails = sorted(u.email for u in db.query(User).all() if u.role == "admin")
print("RESULT " + json.dumps({"admins": roles.count("admin"), "admin_emails": admin_emails, "users": len(roles), "errors": errors[:3]}))
"""


def _run_race(role_management: bool, database_url: str | None = None, db_lock_only: bool = False) -> dict:
    """Run 20 simultaneous first OAuth callbacks in a subprocess; return its RESULT json."""
    with tempfile.TemporaryDirectory(prefix="rocket-race-") as tmp:
        data = Path(tmp) / "data"
        data.mkdir()
        env = {
            **os.environ,
            "DATA_DIR": str(data),
            "DATABASE_URL": database_url or f"sqlite:///{(data / 'webui.db').as_posix()}",
            "WEBUI_SECRET_KEY": "test-secret-key-not-for-production",
            "OFFLINE_MODE": "true",
            "ENABLE_OAUTH_SIGNUP": "true",
            "VECTOR_DB": "test-stub",
            "ANONYMIZED_TELEMETRY": "false",
            "SCARF_NO_ANALYTICS": "true",
            "DO_NOT_TRACK": "true",
        }
        proc = subprocess.run(
            [sys.executable, "-c", _RACE_SCRIPT, str(BACKEND_DIR), "20", "1" if role_management else "0", "1" if db_lock_only else "0"],
            env=env,
            capture_output=True,
            text=True,
            timeout=300,
        )
        line = next((l for l in proc.stdout.splitlines() if l.startswith("RESULT ")), None)
        assert line, f"race script failed:\n{proc.stdout[-1500:]}\n{proc.stderr[-1500:]}"
        return json.loads(line[len("RESULT "):])


def test_ghsa_h3ww_simultaneous_first_logins_create_one_admin():
    """GHSA-h3ww-q6xx-w7x3: 20 simultaneous OAuth callbacks on an empty database.

    Runs in a subprocess with its own temporary SQLite database (the session
    fixture database already has users). ENABLE_OAUTH_ROLE_MANAGEMENT is off,
    so the "first user becomes admin" rule applies; exactly one admin may exist.
    """
    result = _run_race(role_management=False)
    assert result["users"] == 20 and not result["errors"], result
    assert result["admins"] == 1, f"20 simultaneous first logins produced {result}"


def test_ghsa_h3ww_role_management_roles_come_from_provider():
    """With ENABLE_OAUTH_ROLE_MANAGEMENT=true the first-user rule does not apply.

    Only the callback whose provider roles contain ``rocket-admin`` (user 3)
    is admin, however the callbacks interleave; the first one to arrive is not.
    """
    result = _run_race(role_management=True)
    assert result["users"] == 20 and not result["errors"], result
    assert result["admins"] == 1 and result["admin_emails"] == ["user3@example.test"], result


def _postgres_admin_url() -> str | None:
    env_file = Path(__file__).resolve().parents[2] / ".env"
    if not env_file.exists():
        return None
    vals = {}
    for line in env_file.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip().strip('"').strip("'")
    if not vals.get("POSTGRES_PASSWORD"):
        return None
    from urllib.parse import quote

    return (
        f"postgresql://{quote(vals.get('POSTGRES_USER', 'rocket'))}:{quote(vals['POSTGRES_PASSWORD'])}"
        f"@127.0.0.1:{vals.get('POSTGRES_PORT', '17102')}"
    )


def test_ghsa_h3ww_advisory_lock_on_postgres():
    """Same race against the local Postgres, in a temporary database that is dropped afterwards.

    The in-process lock is disabled, so only ``pg_advisory_xact_lock`` can serialise the callbacks.
    """
    base = _postgres_admin_url()
    if base is None:
        pytest.skip("no Postgres credentials in .env")
    sqlalchemy = pytest.importorskip("sqlalchemy")
    admin = sqlalchemy.create_engine(f"{base}/postgres", isolation_level="AUTOCOMMIT")
    name = f"rocket_race_{uuid.uuid4().hex[:8]}"
    try:
        with admin.connect() as c:
            c.execute(sqlalchemy.text(f'CREATE DATABASE "{name}"'))
    except Exception as exc:  # not reachable or no permission
        pytest.skip(f"Postgres not available: {type(exc).__name__}")
    try:
        result = _run_race(role_management=False, database_url=f"{base}/{name}", db_lock_only=True)
        assert result["users"] == 20 and not result["errors"], result
        assert result["admins"] == 1, result
    finally:
        with admin.connect() as c:
            c.execute(
                sqlalchemy.text(
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = :n"
                ),
                {"n": name},
            )
            c.execute(sqlalchemy.text(f'DROP DATABASE IF EXISTS "{name}"'))
        admin.dispose()


# ---------------------------------------------------------------- GHSA-74h3
def test_ghsa_74h3_foreign_session_id_in_chat_body_is_ignored(
    webui_app, client, admin, user_b, monkeypatch
):
    """GHSA-74h3-cxq7-vc5q: ``session_id`` in the /api/chat/completions body is trusted.

    The admin posts a body whose ``session_id`` is the Socket.IO sid of user B.
    The event emitter built from the resulting metadata must never address
    that sid (it is not a sid of the caller).
    """
    import open_webui.main as main_mod
    import open_webui.socket.main as socket_mod

    foreign = "foreign-sid-of-user-b"
    emitted: list = []

    async def fake_emit(event, data=None, to=None, **kw):
        emitted.append(to)

    async def fake_payload(request, form_data, user, metadata, model):
        return form_data, metadata, {}

    async def fake_handler(request, form_data, user):
        return {}

    async def fake_response(request, response, form_data, user, metadata, model, events, tasks):
        await socket_mod.get_event_emitter(metadata, update_db=False)(
            {"type": "status", "data": {"description": "probe", "done": True}}
        )
        return {"ok": True}

    monkeypatch.setattr(socket_mod.sio, "emit", fake_emit)
    monkeypatch.setattr(main_mod, "process_chat_payload", fake_payload)
    monkeypatch.setattr(main_mod, "chat_completion_handler", fake_handler)
    monkeypatch.setattr(main_mod, "process_chat_response", fake_response)
    _set_config_attr(monkeypatch, webui_app.app.state, "MODELS", {"probe-model": {"id": "probe-model"}})
    monkeypatch.setitem(socket_mod.SESSION_POOL, foreign, {"id": user_b.id})
    monkeypatch.setitem(socket_mod.USER_POOL, user_b.id, [foreign])

    r = client.post(
        "/api/chat/completions",
        headers=admin.headers,
        json={
            "model": "probe-model",
            "messages": [{"role": "user", "content": "hi"}],
            "session_id": foreign,
            "chat_id": "probe-chat",
            "id": "probe-message",
        },
    )
    assert r.status_code in (200, 400, 403, 404), r.text
    assert foreign not in emitted, f"events were sent to a foreign sid; emit targets: {emitted}"


def test_ghsa_74h3_own_session_id_still_receives_events(monkeypatch):
    """The caller's own sid keeps receiving chat events and calls; a foreign sid gets no call."""
    import asyncio

    import open_webui.socket.main as socket_mod

    emitted: list = []
    called: list = []

    async def fake_emit(event, data=None, to=None, **kw):
        emitted.append(to)

    async def fake_call(event, data=None, to=None, **kw):
        called.append(to)
        return "ok"

    monkeypatch.setattr(socket_mod.sio, "emit", fake_emit)
    monkeypatch.setattr(socket_mod.sio, "call", fake_call)
    monkeypatch.setitem(socket_mod.SESSION_POOL, "own-sid", {"id": "u-own"})
    monkeypatch.setitem(socket_mod.USER_POOL, "u-own", ["own-sid"])

    info = {"user_id": "u-own", "session_id": "own-sid", "chat_id": "c", "message_id": "m"}
    asyncio.run(socket_mod.get_event_emitter(info, update_db=False)({"type": "status", "data": {}}))
    assert emitted == ["own-sid"]
    assert asyncio.run(socket_mod.get_event_call(info)({"type": "input"})) == "ok"
    assert called == ["own-sid"]

    foreign_info = {**info, "session_id": "someone-elses-sid"}
    assert asyncio.run(socket_mod.get_event_call(foreign_info)({"type": "input"})) is None
    assert called == ["own-sid"]


# ----------------------------------------------------- GHSA-m8f9 / GHSA-vvxm
def _transcribe_write_path(client, user, monkeypatch, filename: str):
    """Upload an 'audio' file named ``filename`` and return the path the server writes it to."""
    import open_webui.routers.audio as audio_mod

    written: list[str] = []

    def fake_open(path, mode="r", *a, **k):
        if "w" in mode and "transcriptions" in str(path).replace("\\", "/"):
            written.append(str(path))
            return io.BytesIO()
        return open(path, mode, *a, **k)  # noqa: SIM115

    monkeypatch.setattr(audio_mod, "open", fake_open, raising=False)
    monkeypatch.setattr(audio_mod, "compress_audio", lambda p: p)
    monkeypatch.setattr(audio_mod, "transcribe", lambda request, p: {"text": ""})
    r = client.post(
        "/api/v1/audio/transcriptions",
        headers=user.headers,
        files={"file": (filename, b"RIFFxxxxWAVE", "audio/wav")},
    )
    return r, written


SAFE_AUDIO_NAME = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\.(mp3|wav|webm|m4a|ogg|mp4)$")


def test_ghsa_m8f9_audio_extension_comes_from_fixed_list(client, user_a, monkeypatch):
    """GHSA-m8f9-9whg-f4xr: stored XSS through the extension of an uploaded 'audio' file.

    ``evil.html`` declared as ``audio/wav`` must not be stored as ``<uuid>.html``
    (the cache is served with a content type guessed from the extension).
    """
    r, written = _transcribe_write_path(client, user_a, monkeypatch, "evil.html")
    assert written, f"nothing written (status {r.status_code}): {r.text}"
    name = os.path.basename(written[0].replace("\\", "/"))
    assert SAFE_AUDIO_NAME.match(name), f"stored as {name!r}"


def test_ghsa_vvxm_audio_path_has_no_client_controlled_segments(client, user_a, monkeypatch):
    """GHSA-vvxm-vxmr-624h: path injection through the filename of /audio/transcriptions.

    ``x.a/b`` yields the extension ``a/b`` and the path ``<uuid>.a/b``. The
    path must be exactly ``<transcriptions dir>/<uuid>.<fixed extension>``.
    """
    r, written = _transcribe_write_path(client, user_a, monkeypatch, "x.a/b")
    assert written, f"nothing written (status {r.status_code}): {r.text}"
    path = written[0].replace("\\", "/")
    parent, name = path.rsplit("/", 1)
    assert parent.endswith("audio/transcriptions"), f"parent directory is {parent!r}"
    assert SAFE_AUDIO_NAME.match(name), f"stored as {name!r}"


# ---------------------------------------------------------------- GHSA-8gh5
@pytest.fixture()
def stored_active_files(user_a, tmp_path):
    from open_webui.models.files import FileForm, Files

    out = {}
    samples = {
        "html": ("page.html", "text/html", "<script>alert(document.domain)</script>"),
        "svg": ("pic.svg", "image/svg+xml", '<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"/>'),
    }
    for kind, (name, ctype, body) in samples.items():
        path = tmp_path / name
        path.write_text(body, encoding="utf-8")
        fid = str(uuid.uuid4())
        Files.insert_new_file(
            user_a.id,
            FileForm(
                id=fid,
                filename=name,
                path=str(path),
                meta={"name": name, "content_type": ctype, "size": len(body)},
            ),
        )
        out[kind] = fid
    return out


def _is_inline_active(resp) -> bool:
    disposition = resp.headers.get("content-disposition", "").lower()
    ctype = resp.headers.get("content-type", "").lower()
    active = ctype.startswith(("text/html", "image/svg", "application/xhtml"))
    return active and not disposition.startswith("attachment")


@pytest.mark.parametrize("kind", ["html", "svg"])
def test_ghsa_8gh5_uploaded_html_and_svg_are_not_served_inline(
    client, user_a, stored_active_files, kind
):
    """GHSA-8gh5-qqh8-hq3x: limited stored XSS via an uploaded HTML file.

    ``GET /files/{id}/content/html`` answers with ``text/html`` (or SVG) and no
    ``Content-Disposition: attachment``, so the browser runs it in the app origin.
    """
    r = client.get(f"/api/v1/files/{stored_active_files[kind]}/content/html", headers=user_a.headers)
    assert r.status_code in (200, 403, 404), r.text
    assert not _is_inline_active(r), (
        f"{kind}: content-type={r.headers.get('content-type')!r} "
        f"content-disposition={r.headers.get('content-disposition')!r}"
    )


@pytest.mark.parametrize("kind", ["html", "svg"])
def test_ghsa_8gh5_guard_content_endpoint_serves_active_types_as_attachment(
    client, user_a, stored_active_files, kind
):
    """Guard for GHSA-8gh5: ``GET /files/{id}/content`` already forces download."""
    r = client.get(f"/api/v1/files/{stored_active_files[kind]}/content", headers=user_a.headers)
    assert r.status_code == 200, r.text
    assert not _is_inline_active(r)


# ----------------------------------------------- GHSA-6gh2 / j6w6 / v2qm
BAD_SCHEMES = [
    "javascript:alert(1)",
    "data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==",
    "data:image/svg+xml;base64,PHN2ZyBvbmxvYWQ9YWxlcnQoMSk+",
]
EXTERNAL_URL = "http://attacker.example/pixel.png?uid=1"


def _stored_profile_image(client, user, value: str):
    """Set the profile image through the API. Return (status, stored value or None)."""
    r = client.post(
        "/api/v1/auths/update/profile",
        headers=user.headers,
        json={"name": "probe", "profile_image_url": value},
    )
    if r.status_code != 200:
        return r.status_code, None
    return r.status_code, r.json().get("profile_image_url")


@pytest.mark.parametrize("value", BAD_SCHEMES)
def test_ghsa_6gh2_profile_image_rejects_executable_schemes(client, user_a, value):
    """GHSA-6gh2-q7cp-9qf6: stored XSS through the profile picture (``javascript:``, HTML/SVG data URLs)."""
    status, stored = _stored_profile_image(client, user_a, value)
    try:
        assert status != 200 or stored not in BAD_SCHEMES, f"stored {stored!r}"
        assert stored is None or not stored.lower().startswith(("javascript:", "data:text/html", "data:image/svg"))
    finally:
        _stored_profile_image(client, user_a, "/user.png")


def test_ghsa_j6w6_profile_image_external_url_is_not_stored_as_is(client, user_a):
    """GHSA-j6w6-986j-2m2m: image URL pointing at another origin (CSRF/tracking via ``<img>``).

    The server must refuse it or replace it by a local path / ``data:image`` raster.
    """
    status, stored = _stored_profile_image(client, user_a, EXTERNAL_URL)
    try:
        assert stored is None or not re.match(r"^https?://", stored, re.I), f"stored {stored!r}"
    finally:
        _stored_profile_image(client, user_a, "/user.png")


@pytest.mark.parametrize("value", BAD_SCHEMES + [EXTERNAL_URL])
def test_ghsa_v2qm_model_profile_image_rejects_executable_and_external_urls(client, admin, value):
    """GHSA-v2qm-5wxj-qhj7: stored XSS to account takeover through a model profile image."""
    mid = f"probe-{uuid.uuid4().hex[:8]}"
    r = client.post(
        "/api/v1/models/create",
        headers=admin.headers,
        json={
            "id": mid,
            "name": mid,
            "meta": {"profile_image_url": value},
            "params": {},
        },
    )
    try:
        if r.status_code == 200:
            stored = (r.json().get("meta") or {}).get("profile_image_url")
            assert stored != value, f"model stored profile_image_url {stored!r}"
    finally:
        client.delete("/api/v1/models/model/delete", headers=admin.headers, params={"id": mid})


# ---------------------------------------------------- GHSA-65pg / GHSA-m69w
def test_ghsa_65pg_rag_status_requires_authentication(webui_app):
    """GHSA-65pg-qhhw-mxwg: unauthenticated RAG configuration disclosure."""
    r = _unauthenticated_client(webui_app).get("/api/v1/retrieval/")
    assert r.status_code in (401, 403), f"{r.status_code}: {r.text[:200]}"


def test_ghsa_m69w_memory_embeddings_require_authentication(webui_app):
    """GHSA-m69w-p7m4-585j: unauthenticated memory embedding endpoint (cost and DoS)."""
    r = _unauthenticated_client(webui_app).get("/api/v1/memories/ef")
    assert r.status_code in (401, 403), f"{r.status_code}: {r.text[:200]}"


def test_ghsa_65pg_m69w_guard_authenticated_routes_still_reject_anonymous_memories_list(webui_app):
    """Guard: ``GET /memories/`` already requires a verified user."""
    r = _unauthenticated_client(webui_app).get("/api/v1/memories/")
    assert r.status_code in (401, 403)


# ------------------------------------------- GHSA-r472 / 26gm / 7r7x (task 10.3)


def _rw_acl(user):
    return {
        "read": {"group_ids": [], "user_ids": [user.id]},
        "write": {"group_ids": [], "user_ids": [user.id]},
    }


def test_ghsa_r472_knowledge_create_drops_unreadable_file_ids(
    client, user_a, user_b, factories, webui_app, monkeypatch
):
    """GHSA-r472-mw7m-967f: a base cannot reference another user's private file."""
    import copy

    config = webui_app.app.state.config
    perms = copy.deepcopy(config.USER_PERMISSIONS)
    perms.setdefault("workspace", {})["knowledge"] = True
    _set_config_attr(monkeypatch, config, "USER_PERMISSIONS", perms)
    secret = factories.file(user_a, filename="secret-r472.txt")
    own = factories.file(user_b, filename="own-r472.txt")
    resp = client.post(
        "/api/v1/knowledge/create",
        json={
            "name": "k",
            "description": "d",
            "data": {"file_ids": [secret.id, own.id]},
        },
        headers=user_b.headers,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["data"]["file_ids"] == [own.id]


def test_ghsa_26gm_removing_file_from_shared_base_keeps_foreign_file(
    client, user_a, user_b, factories
):
    """GHSA-26gm-93rw-cchf: a write-grantee of a base must not delete the owner's file."""
    from open_webui.models.files import Files
    from open_webui.models.knowledge import Knowledges

    kb = factories.knowledge(user_a, name="shared", access_control=_rw_acl(user_b))
    file = factories.file(user_a, filename="owner-file.txt")
    Files.update_file_metadata_by_id(file.id, {"collection_name": kb.id})
    Knowledges.update_knowledge_data_by_id(kb.id, {"file_ids": [file.id]})

    resp = client.post(
        f"/api/v1/knowledge/{kb.id}/file/remove",
        json={"file_id": file.id},
        headers=user_b.headers,
    )
    assert resp.status_code == 200, resp.text
    assert Files.get_file_by_id(file.id) is not None
    assert Knowledges.get_knowledge_by_id(kb.id).data["file_ids"] == []


def test_ghsa_26gm_read_only_user_cannot_remove_file(client, user_a, user_b, factories):
    from open_webui.models.files import Files
    from open_webui.models.knowledge import Knowledges

    acl = {"read": {"group_ids": [], "user_ids": [user_b.id]}, "write": {"group_ids": [], "user_ids": []}}
    kb = factories.knowledge(user_a, name="ro", access_control=acl)
    file = factories.file(user_a)
    Knowledges.update_knowledge_data_by_id(kb.id, {"file_ids": [file.id]})
    resp = client.post(
        f"/api/v1/knowledge/{kb.id}/file/remove",
        json={"file_id": file.id},
        headers=user_b.headers,
    )
    assert resp.status_code == 403
    assert Files.get_file_by_id(file.id) is not None


def test_ghsa_7r7x_upload_into_foreign_knowledge_requires_write(
    user_a, user_b, factories
):
    """GHSA-7r7x-gjvr-448g: ``knowledge_id`` in the upload metadata needs write on the base."""
    from types import SimpleNamespace

    from fastapi import HTTPException

    from open_webui.routers.files import upload_file

    kb = factories.knowledge(user_a, name="private-7r7x", access_control={})
    stub = SimpleNamespace(content_type="text/plain", filename="x.txt", file=None)
    with pytest.raises(HTTPException) as exc:
        upload_file(
            request=None,
            file=stub,
            user=SimpleNamespace(id=user_b.id, role="user"),
            file_metadata={"knowledge_id": kb.id},
            process=False,
        )
    assert exc.value.status_code in (403, 404)


# ----------------------------------------------- models and completions (task 10.4)


def _read_only_acl(user):
    return {
        "read": {"group_ids": [], "user_ids": [user.id]},
        "write": {"group_ids": [], "user_ids": []},
    }


def _model_with_system_prompt(owner, secret, access_control):
    from open_webui.models.models import ModelForm, ModelMeta, ModelParams, Models

    mid = f"sp-{uuid.uuid4().hex[:8]}"
    model = Models.insert_new_model(
        ModelForm(
            id=mid,
            base_model_id="base-x",
            name=mid,
            meta=ModelMeta(),
            params=ModelParams(system=secret, temperature=0.1),
            access_control=access_control,
        ),
        owner.id,
    )
    assert model is not None
    return model


def test_ghsa_h2cw_jh9g_model_detail_hides_system_prompt_from_read_only(
    client, user_a, user_b, admin
):
    """GHSA-h2cw-7qw9-56xr and GHSA-jh9g-8jqw-m2qx: read-only viewers do not
    receive the system prompt or params; the owner and the admin do."""
    secret = f"SYSTEM-{uuid.uuid4().hex}"
    model = _model_with_system_prompt(user_a, secret, _read_only_acl(user_b))

    as_b = client.get("/api/v1/models/model", params={"id": model.id}, headers=user_b.headers)
    assert as_b.status_code == 200, as_b.text
    assert secret not in as_b.text
    assert as_b.json()["params"] == {}

    for who in (user_a, admin):
        full = client.get("/api/v1/models/model", params={"id": model.id}, headers=who.headers)
        assert full.status_code == 200
        assert full.json()["params"]["system"] == secret


def test_ghsa_h2cw_jh9g_models_listing_hides_system_prompt_from_read_only(
    client, webui_app, user_a, user_b
):
    """The ``/api/models`` listing applies the same rule."""
    from open_webui.main import _hide_model_details

    secret = f"SYSTEM-{uuid.uuid4().hex}"
    model = _model_with_system_prompt(user_a, secret, _read_only_acl(user_b))
    entry = {"id": model.id, "name": model.id, "info": model.model_dump()}
    from open_webui.models.users import Users

    shown_b = _hide_model_details(entry, Users.get_user_by_id(user_b.id))
    shown_a = _hide_model_details(entry, Users.get_user_by_id(user_a.id))
    assert secret not in json.dumps(shown_b, default=str)
    assert shown_a["info"]["params"]["system"] == secret
    assert entry["info"]["params"]["system"] == secret  # shared state is not mutated


def test_ghsa_v6qf_bypass_filter_query_parameter_is_ignored(client, user_b, user_a, factories):
    """GHSA-v6qf-75pr-p96m: ``?bypass_filter=true`` does not skip the access check."""
    private = factories.model(user_a, base_model_id="base-x", access_control={})
    r = client.post(
        "/openai/chat/completions?bypass_filter=true",
        json={"model": private.id, "messages": [{"role": "user", "content": "hi"}]},
        headers=user_b.headers,
    )
    assert r.status_code in (403, 404)


def test_ghsa_hp5m_openai_passthrough_requires_accessible_model(client, user_a, user_b, factories):
    """GHSA-hp5m-24vp-vq2q: the passthrough route refuses unregistered and private models."""
    private = factories.model(user_a, base_model_id="base-x", access_control={})
    for model in ("base-x", private.id, None):
        body = {"input": "x"} if model is None else {"model": model, "input": "x"}
        r = client.post("/openai/responses", json=body, headers=user_b.headers)
        assert r.status_code == 403, (model, r.status_code)


def test_ghsa_vjqm_forged_model_knowledge_is_filtered_on_create(
    client, webui_app, user_a, user_b, factories, monkeypatch
):
    """GHSA-vjqm-6gcc-62cr: ``meta.knowledge`` keeps only what the creator can read."""
    import copy

    from open_webui.models.models import Models

    private_kb = factories.knowledge(user_a, name="kb-vjqm", access_control={})
    own_kb = factories.knowledge(user_b, name="own-vjqm", access_control={})
    secret_file = factories.file(user_a, filename="vjqm.txt")
    mid = f"vjqm-{uuid.uuid4().hex[:8]}"
    config = webui_app.app.state.config
    perms = copy.deepcopy(config.USER_PERMISSIONS)
    perms.setdefault("workspace", {})["models"] = True
    _set_config_attr(monkeypatch, config, "USER_PERMISSIONS", perms)
    r = client.post(
        "/api/v1/models/create",
        json={
            "id": mid,
            "base_model_id": "base-x",
            "name": mid,
            "meta": {
                "knowledge": [
                    {"id": private_kb.id, "type": "collection", "name": "x"},
                    {"id": own_kb.id, "type": "collection", "name": "y"},
                    {"id": secret_file.id, "type": "file", "name": "z"},
                    {"collection_name": private_kb.id},
                ]
            },
            "params": {},
            "access_control": None,
        },
        headers=user_b.headers,
    )
    assert r.status_code == 200, r.text
    kept = Models.get_model_by_id(mid).meta.model_dump()["knowledge"]
    assert [k.get("id") for k in kept] == [own_kb.id]


def test_ghsa_hm62_unknown_or_disabled_backend_index_is_404(client, user_b, webui_app):
    """GHSA-hm62-64q2-6gxw: an explicit backend index is checked against the configured connections."""
    config = webui_app.app.state.config
    saved = (config.OPENAI_API_BASE_URLS, config.OPENAI_API_KEYS, config.OPENAI_API_CONFIGS)
    config.OPENAI_API_BASE_URLS = ["http://a.test/v1", "http://b.test/v1"]
    config.OPENAI_API_KEYS = ["k0", "k1"]
    config.OPENAI_API_CONFIGS = {"1": {"enable": False}}
    try:
        for idx in (-1, 2, 99, 1):
            r = client.get(f"/openai/models/{idx}", headers=user_b.headers)
            assert r.status_code == 404, (idx, r.status_code)
    finally:
        config.OPENAI_API_BASE_URLS, config.OPENAI_API_KEYS, config.OPENAI_API_CONFIGS = saved


def test_ghsa_wch8_image_url_with_foreign_file_id_is_dropped(user_a, user_b, factories):
    """GHSA-wch8-mhj5-9frg: ``image_url`` parts that cite a file the caller cannot read are removed."""
    from open_webui.models.users import Users
    from open_webui.utils.rocket_acl import filter_message_file_refs

    secret = factories.file(user_a, filename="wch8.png")
    own = factories.file(user_b, filename="own.png")
    b = Users.get_user_by_id(user_b.id)
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "look"},
                {"type": "image_url", "image_url": {"url": f"/api/v1/files/{secret.id}/content"}},
                {"type": "image_url", "image_url": {"url": f"/api/v1/files/{own.id}/content"}},
                {"type": "image_url", "image_url": {"url": "data:image/png;base64,AAAA"}},
            ],
        },
        {"role": "user", "content": "plain"},
    ]
    cleaned = filter_message_file_refs(b, messages)
    urls = [p["image_url"]["url"] for p in cleaned[0]["content"] if p["type"] == "image_url"]
    assert urls == [f"/api/v1/files/{own.id}/content", "data:image/png;base64,AAAA"]
    assert cleaned[1] == {"role": "user", "content": "plain"}
    assert messages[0]["content"][1]["image_url"]["url"].endswith(f"{secret.id}/content")


def test_ghsa_hr43_folder_form_ignores_extra_fields(webui_app):
    """GHSA-hr43-rjmr-7wmm: mass assignment via ``extra="allow"`` on FolderForm."""
    from open_webui.models.feedbacks import FeedbackForm
    from open_webui.models.folders import FolderForm

    form = FolderForm(name="x", user_id="victim", id="forged", parent_id="p")
    assert form.model_dump() == {"name": "x"}
    fb = FeedbackForm(type="rating", user_id="victim", id="forged")
    dumped = fb.model_dump()
    assert "user_id" not in dumped and "id" not in dumped


# ------------------------------------------------ GHSA-9cxp / 26g9 / vrhc (task 15.3)
def test_ghsa_9cxp_removed_file_grants_no_access_through_stale_metadata(
    user_a, user_b, factories
):
    """GHSA-9cxp-636w-4997: a collaborator keeps read/write on a file removed from the base."""
    from open_webui.models.files import Files
    from open_webui.models.knowledge import Knowledges
    from open_webui.routers.files import has_access_to_file

    kb = factories.knowledge(user_a, name="shared-9cxp", access_control=_rw_acl(user_b))
    file = factories.file(user_a, filename="owner-9cxp.txt")
    Files.update_file_metadata_by_id(file.id, {"collection_name": kb.id})
    Knowledges.update_knowledge_data_by_id(kb.id, {"file_ids": [file.id]})
    assert has_access_to_file(file.id, "read", user_b) is True
    assert has_access_to_file(file.id, "write", user_b) is True

    # The file leaves the base but ``meta.collection_name`` stays behind.
    Knowledges.update_knowledge_data_by_id(kb.id, {"file_ids": []})
    assert has_access_to_file(file.id, "read", user_b) is False
    assert has_access_to_file(file.id, "write", user_b) is False


def test_ghsa_26g9_vrhc_guard_unrelated_user_has_no_file_access(user_a, user_b, factories):
    """GHSA-26g9-27vm-x3q8 and GHSA-vrhc-3fr6-pc3c: this version has no shared-chat branch
    and no chat-file link. Access comes only from owner, admin or a readable base, so a
    forged ``collection_name`` or a base the user cannot read gives nothing."""
    from open_webui.models.files import Files
    from open_webui.routers.files import has_access_to_file

    private_kb = factories.knowledge(user_a, name="private-26g9", access_control={})
    file = factories.file(user_a, filename="owner-26g9.txt")
    Files.update_file_metadata_by_id(file.id, {"collection_name": private_kb.id})
    assert has_access_to_file(file.id, "read", user_b) is False
    assert has_access_to_file(file.id, "write", user_b) is False
    Files.update_file_metadata_by_id(file.id, {"collection_name": "forged-id"})
    assert has_access_to_file(file.id, "read", user_b) is False