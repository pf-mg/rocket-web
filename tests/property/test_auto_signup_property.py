"""Feature: rocket-web, Property 5: Cadastro automatico e idempotente por e-mail

With ENABLE_OAUTH_SIGNUP on, the first successful login of an unseen e-mail
creates exactly one user; later logins for the same e-mail never create a
second one and resolve to the existing user.

LIMITATION: the Open WebUI backend (``open_webui``, SQLAlchemy, authlib) is not
installed in this environment, so ``OAuthManager.handle_callback`` cannot be
imported. The test therefore drives the real Mock_OIDC fixture (authorize ->
token over HTTP) to obtain genuine id_token claims, and feeds them to a
reference model of the user-resolution branch of ``handle_callback``
(web/backend/open_webui/utils/oauth.py: lowercase e-mail, lookup by oauth sub,
else ENABLE_OAUTH_SIGNUP insert) backed by an isolated temporary SQLite DB with
a UNIQUE e-mail constraint. It does not exercise the production code itself.

**Validates: Requirements 5.6**
"""
import base64
import json
import sqlite3
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings, strategies as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fixtures.mock_oidc import ALLOWED_DOMAIN, MockOIDC  # noqa: E402
from fixtures.temp_db import TempSQLiteDB  # noqa: E402

REDIRECT = "http://127.0.0.1:1/oauth/oidc/callback"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def _oidc_login_claims(oidc: MockOIDC, email: str) -> dict:
    """Run authorize + token against Mock_OIDC and return the id_token claims."""
    oidc.email = email
    q = urllib.parse.urlencode(
        {"client_id": oidc.client_id, "redirect_uri": REDIRECT, "state": "s", "nonce": "n"}
    )
    try:
        _opener.open(f"{oidc.issuer}/authorize?{q}")
        raise AssertionError("authorize should redirect")
    except urllib.error.HTTPError as e:
        loc = e.headers["Location"]
    code = urllib.parse.parse_qs(urllib.parse.urlparse(loc).query)["code"][0]
    body = urllib.parse.urlencode(
        {
            "grant_type": "authorization_code",
            "code": code,
            "client_id": oidc.client_id,
            "client_secret": oidc.client_secret,
            "redirect_uri": REDIRECT,
        }
    ).encode()
    tok = json.load(urllib.request.urlopen(urllib.request.Request(f"{oidc.issuer}/token", body)))
    payload = tok["id_token"].split(".")[1]
    return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))


class UserStore:
    """Users table with the constraints of Open WebUI's ``user`` table."""

    def __init__(self, db: TempSQLiteDB):
        self.con = db.connect()
        self.con.execute(
            "CREATE TABLE user (id INTEGER PRIMARY KEY AUTOINCREMENT,"
            " email TEXT NOT NULL UNIQUE, oauth_sub TEXT UNIQUE)"
        )

    def by_sub(self, sub):
        return self.con.execute("SELECT id FROM user WHERE oauth_sub=?", (sub,)).fetchone()

    def by_email(self, email):
        return self.con.execute("SELECT id FROM user WHERE email=?", (email,)).fetchone()

    def insert(self, email, sub):
        return self.con.execute("INSERT INTO user (email, oauth_sub) VALUES (?,?)", (email, sub)).lastrowid

    def count(self, email=None):
        if email is None:
            return self.con.execute("SELECT COUNT(*) FROM user").fetchone()[0]
        return self.con.execute("SELECT COUNT(*) FROM user WHERE email=?", (email,)).fetchone()[0]


def handle_callback_model(store: UserStore, claims: dict, enable_oauth_signup: bool = True) -> int:
    """Mirror of the user-resolution path of OAuthManager.handle_callback."""
    email = claims["email"].lower()
    sub = f"oidc@{claims['sub']}"
    user = store.by_sub(sub)
    if not user:
        if not enable_oauth_signup:
            raise PermissionError("signup disabled")
        if store.by_email(email):
            raise ValueError("EMAIL_TAKEN")
        return store.insert(email, sub)
    return user[0]


local = st.text("abcdefghijklmnopqrstuvwxyz0123456789", min_size=1, max_size=12)
emails = st.builds(lambda l, up: (l.upper() if up else l) + "@" + ALLOWED_DOMAIN, local, st.booleans())


@pytest.fixture(scope="module")
def oidc():
    with MockOIDC() as server:
        yield server


@settings(max_examples=25, deadline=None, suppress_health_check=list(HealthCheck))
@given(email=emails, extra_logins=st.integers(min_value=1, max_value=4), other=local)
def test_auto_signup_is_idempotent_per_email(oidc, email, extra_logins, other):
    with TempSQLiteDB() as db:
        store = UserStore(db)
        # An unrelated, already-registered user must not be affected.
        other_email = f"other-{other}@{ALLOWED_DOMAIN}"
        if other_email != email.lower():
            handle_callback_model(store, _oidc_login_claims(oidc, other_email))
        before = store.count()

        first_id = handle_callback_model(store, _oidc_login_claims(oidc, email))
        assert store.count() == before + 1
        assert store.count(email.lower()) == 1

        for _ in range(extra_logins):
            assert handle_callback_model(store, _oidc_login_claims(oidc, email)) == first_id
            assert store.count() == before + 1
            assert store.count(email.lower()) == 1


def test_signup_disabled_creates_no_user(oidc):
    with TempSQLiteDB() as db:
        store = UserStore(db)
        with pytest.raises(PermissionError):
            handle_callback_model(store, _oidc_login_claims(oidc, f"new@{ALLOWED_DOMAIN}"), enable_oauth_signup=False)
        assert store.count() == 0
