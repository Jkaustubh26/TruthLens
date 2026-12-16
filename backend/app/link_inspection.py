"""Resolve user-selected links without downloading video or running remote HTML."""
import json
import re
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx

from .schemas import LinkResult
from .url_import import import_article, pinned_read, resolve_public

YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}
INSTAGRAM_HOSTS = {"instagram.com", "www.instagram.com", "m.instagram.com"}
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
REEL_PATH = re.compile(r"/(?:[A-Za-z0-9_.]+/)?reels?/([A-Za-z0-9_-]{1,64})/?")
FETCH_ERRORS = (ValueError, OSError, httpx.HTTPError)


def youtube_preview(video_id):
    watch = f"https://www.youtube.com/watch?v={video_id}"
    params = urlencode({"url": watch, "format": "json"})
    url, host, ip = resolve_public(f"https://www.youtube.com/oembed?{params}")
    with httpx.Client(timeout=httpx.Timeout(5, connect=3), trust_env=False,
                      follow_redirects=False) as client:
        data = pinned_read(client, url, host, ip, url.path, ("application/json",))
    payload = json.loads(data)
    if not isinstance(payload, dict) or payload.get("provider_name") != "YouTube":
        return None
    title = payload.get("title")
    return title.strip()[:300] if isinstance(title, str) and title.strip() else None


def inspect_link(link):
    url = urlsplit(link)
    if (url.scheme != "https" or not url.hostname or url.username is not None
            or url.password is not None or url.port not in (None, 443)
            or any(character.isspace() or ord(character) < 32 for character in link)
            or "\\" in link):
        raise ValueError("Enter an HTTPS link without credentials or a custom port.")

    if url.hostname in YOUTUBE_HOSTS:
        if url.hostname == "youtu.be":
            video_id = url.path.removeprefix("/").removesuffix("/")
        elif url.path.startswith("/shorts/"):
            video_id = url.path.removeprefix("/shorts/").removesuffix("/")
        else:
            video_id = parse_qs(url.query).get("v", [""])[0] if url.path == "/watch" else ""
        if not VIDEO_ID.fullmatch(video_id):
            raise ValueError("Paste a direct YouTube Short or video link.")
        canonical = (
            f"https://www.youtube.com/shorts/{video_id}"
            if url.path.startswith("/shorts/")
            else f"https://www.youtube.com/watch?v={video_id}"
        )
        try:
            title = youtube_preview(video_id)
        except FETCH_ERRORS:
            title = None
        return LinkResult(kind="youtube", url=canonical,
                          access="title" if title else "unavailable", title=title)

    if url.hostname in INSTAGRAM_HOSTS:
        match = REEL_PATH.fullmatch(url.path)
        if not match:
            raise ValueError("Paste a direct Instagram Reel link.")
        # Meta's embed endpoint is restricted to display. Keep this a manual handoff.
        return LinkResult(kind="instagram", url=f"https://www.instagram.com/reel/{match[1]}/",
                          access="link_only")

    try:
        article = import_article(link)
    except FETCH_ERRORS:
        return LinkResult(kind="article", url=link, access="unavailable")
    return LinkResult(kind="article", url=link, access="article_text", text=article)
