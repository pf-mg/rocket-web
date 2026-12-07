"""Task 6.1: channels were removed (GHSA-jxwr, GHSA-7rjh, GHSA-c7wp,
GHSA-hmgr, GHSA-jgj3, GHSA-wwhq, GHSA-5gc6, GHSA-mj5r, GHSA-73x5, GHSA-3856).

Every method under /api/v1/channels answers 404 (route not mounted), and the
Socket.IO server has no channel handlers.

**Validates: Requirements 2.5**
"""
import pytest

METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE"]
PATHS = [
    "/api/v1/channels",
    "/api/v1/channels/",
    "/api/v1/channels/create",
    "/api/v1/channels/abc",
    "/api/v1/channels/abc/messages",
    "/api/v1/channels/abc/messages/post",
    "/api/v1/channels/abc/messages/m1/reactions/add",
    "/api/v1/channels/abc/webhooks",
    "/api/v1/channels/webhooks/abc/profile/image",
]


@pytest.mark.parametrize("who", ["anon", "user", "admin"])
@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("path", PATHS)
def test_channel_routes_return_404(client, user_a, admin, who, method, path):
    headers = {"anon": {}, "user": user_a.headers, "admin": admin.headers}[who]
    kwargs = {"json": {}} if method in ("POST", "PUT", "PATCH") else {}
    assert client.request(method, path, headers=headers, **kwargs).status_code == 404


def test_no_channel_socket_events_and_flag_forced_off(webui_app):
    from open_webui.socket.main import sio

    handlers = sio.handlers.get("/", {})
    assert "join-channels" not in handlers
    assert "channel-events" not in handlers
    assert not hasattr(webui_app.app.state.config, "ENABLE_CHANNELS")
    from open_webui import config

    assert config.ENABLE_CHANNELS is False
