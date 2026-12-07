"""Smoke test for the real-app fixtures (users, tokens, object factories)."""


def test_users_and_tokens(client, user_a, user_b, admin):
    r = client.get("/api/v1/auths/", headers=user_a.headers)
    assert r.status_code == 200
    assert r.json()["email"] == user_a.email
    assert r.json()["role"] == "user"
    assert client.get("/api/v1/auths/", headers=user_b.headers).json()["email"] == user_b.email
    assert client.get("/api/v1/auths/", headers=admin.headers).json()["role"] == "admin"
    assert user_a.id != user_b.id


def test_factories_create_owned_objects(factories, user_a, user_b):
    assert factories.file(user_a).user_id == user_a.id
    assert factories.knowledge(user_b).user_id == user_b.id
    assert factories.folder(user_a).user_id == user_a.id
    assert factories.model(user_a).user_id == user_a.id
    assert factories.memory(user_b).user_id == user_b.id
    assert factories.feedback(user_a).user_id == user_a.id
