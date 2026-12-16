import json
from urllib.parse import urlsplit

import httpx
import pytest
from fastapi.testclient import TestClient

from app import link_inspection
from app.main import app


@pytest.fixture
def client():
    with TestClient(app, base_url="http://127.0.0.1:8000") as local:
        yield local


def test_short_exposes_title_only_and_strips_share_query(client, monkeypatch):
    def preview(video_id):
        assert video_id == "3Y9m9ON3gkI"
        return "Public title"
    monkeypatch.setattr(link_inspection, "youtube_preview", preview)
    response = client.post("/api/v1/links/inspect", json={
        "url": "https://www.youtube.com/shorts/3Y9m9ON3gkI?si=tracking",
    })
    assert response.json() == {
        "kind": "youtube", "access": "title", "url": "https://www.youtube.com/shorts/3Y9m9ON3gkI",
        "title": "Public title", "text": None,
    }


def test_youtube_preview_ignores_remote_html(monkeypatch):
    def read(_client, url, host, _ip, path, types):
        assert host == "www.youtube.com"
        assert path == "/oembed"
        assert types == ("application/json",)
        assert "watch%3Fv%3D3Y9m9ON3gkI" in url.query
        return json.dumps({"provider_name": "YouTube", "title": "Title", "html": "<script>untrusted</script>"}).encode()
    monkeypatch.setattr(link_inspection, "resolve_public", lambda url: (urlsplit(url), "www.youtube.com", None))
    monkeypatch.setattr(link_inspection, "pinned_read", read)
    assert link_inspection.youtube_preview("3Y9m9ON3gkI") == "Title"


def test_reel_is_manual_handoff_without_fetch(client, monkeypatch):
    def unexpected(*args):
        pytest.fail("Reel inspection must not fetch Instagram or the article importer")
    monkeypatch.setattr(link_inspection, "import_article", unexpected)
    monkeypatch.setattr(link_inspection, "resolve_public", unexpected)
    response = client.post("/api/v1/links/inspect", json={
        "url": "https://www.instagram.com/reel/CSzbNMyIuzg/?igsh=tracking",
    })
    assert response.json() == {
        "kind": "instagram", "access": "link_only", "url": "https://www.instagram.com/reel/CSzbNMyIuzg/",
        "title": None, "text": None,
    }


def test_unavailable_video_has_no_extracted_text(client, monkeypatch):
    def unavailable(_):
        raise httpx.ConnectTimeout("test timeout")
    monkeypatch.setattr(link_inspection, "youtube_preview", unavailable)
    result = client.post("/api/v1/links/inspect", json={"url": "https://youtu.be/3Y9m9ON3gkI"}).json()
    assert result["access"] == "unavailable"
    assert result["title"] is None and result["text"] is None


def test_article_reuses_safe_importer(client, monkeypatch):
    monkeypatch.setattr(link_inspection, "import_article", lambda _: "Article body")
    result = client.post("/api/v1/links/inspect", json={"url": "https://example.org/article"}).json()
    assert result["access"] == "article_text"
    assert result["text"] == "Article body"


@pytest.mark.parametrize("url", [
    "http://youtube.com/shorts/3Y9m9ON3gkI",
    "https://www.youtube.com:8443/shorts/3Y9m9ON3gkI",
    "https://user@instagram.com/reel/CSzbNMyIuzg/",
    "https://www.youtube.com/shorts/not-an-id",
])
def test_ineligible_links_are_rejected(client, url):
    assert client.post("/api/v1/links/inspect", json={"url": url}).status_code == 422


def test_private_article_yields_no_content(client):
    result = client.post("/api/v1/links/inspect", json={"url": "https://127.0.0.1/private"}).json()
    assert result["access"] == "unavailable"
    assert result["text"] is None
