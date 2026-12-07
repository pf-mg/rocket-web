"""Task 8: with a SPA build present, removed API routes still answer 404.
**Validates: Requirements 2.5**
"""
import pytest


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/channels",
        "/api/v1/tools/",
        "/ollama/api/tags",
        "/api/v1/configs/code_execution",
    ],
)
def test_removed_api_paths_are_404_not_index_html(client, path):
    r = client.get(path)
    assert r.status_code == 404
    assert "rocket-web-test-spa" not in r.text


def test_root_serves_index_html(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "rocket-web-test-spa" in r.text


def test_browser_route_still_falls_back_to_index_html(client):
    assert "rocket-web-test-spa" in client.get("/channels").text
