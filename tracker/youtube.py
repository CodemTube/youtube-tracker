"""Talking to YouTube: resolving channels, reading RSS feeds, detecting Shorts.

Uses only public pages and the public RSS feed, so no API key or quota is needed.
"""

from __future__ import annotations

import re

import feedparser
import requests

RSS_URL = "https://www.youtube.com/feeds/videos.xml?channel_id={}"
SHORTS_URL = "https://www.youtube.com/shorts/{}"
TIMEOUT = 20

CHANNEL_ID_RE = re.compile(r"^UC[\w-]{22}$")
_ID_IN_URL_RE = re.compile(r"youtube\.com/channel/(UC[\w-]{22})")
_ID_IN_PAGE_RES = (
    re.compile(r'<link rel="canonical" href="https://www\.youtube\.com/channel/(UC[\w-]{22})"'),
    re.compile(r'"externalId":"(UC[\w-]{22})"'),
    re.compile(r'"channelId":"(UC[\w-]{22})"'),
)

session = requests.Session()
session.headers.update(
    {
        "User-Agent": "Mozilla/5.0 (compatible; youtube-tracker/1.0)",
        "Accept-Language": "en-US,en;q=0.8",
    }
)
session.cookies.set("CONSENT", "YES+1", domain=".youtube.com")  # skip the EU consent page


def parse_channel_ref(ref: str) -> tuple[str, str]:
    """Classify a channel reference.

    Returns ("id", "UC...") when the ID is already known, or ("page", url) when the
    channel page has to be fetched to find the ID (handles and custom URLs).
    """
    ref = ref.strip()
    if CHANNEL_ID_RE.match(ref):
        return "id", ref
    if ref.startswith("@"):
        return "page", f"https://www.youtube.com/{ref}"
    match = _ID_IN_URL_RE.search(ref)
    if match:
        return "id", match.group(1)
    if "youtube.com/" in ref:
        url = ref if ref.startswith("http") else "https://" + ref.lstrip("/")
        return "page", url.split("?", 1)[0].rstrip("/")
    raise ValueError(f"not a YouTube channel handle, URL or ID: {ref!r}")


def extract_channel_id(html: str) -> str | None:
    """Find the channel ID inside a channel page's HTML."""
    for pattern in _ID_IN_PAGE_RES:
        match = pattern.search(html)
        if match:
            return match.group(1)
    return None


def resolve_channel_id(ref: str, cache: dict[str, str]) -> str:
    """Turn any channel reference into a UC... ID, caching page lookups."""
    kind, value = parse_channel_ref(ref)
    if kind == "id":
        return value
    key = value.lower()
    if key in cache:
        return cache[key]
    resp = session.get(value, timeout=TIMEOUT)
    resp.raise_for_status()
    channel_id = extract_channel_id(resp.text)
    if not channel_id:
        raise ValueError(f"could not find a channel ID on {value}")
    cache[key] = channel_id
    return channel_id


def parse_feed(content: bytes | str) -> list[dict]:
    """Parse a channel RSS feed into video dicts, newest first."""
    feed = feedparser.parse(content)
    videos = []
    for entry in feed.entries:
        video_id = entry.get("yt_videoid")
        if not video_id:
            continue
        thumbs = entry.get("media_thumbnail") or []
        videos.append(
            {
                "id": video_id,
                "title": entry.get("title", ""),
                "url": entry.get("link") or f"https://www.youtube.com/watch?v={video_id}",
                "channel": entry.get("author", ""),
                "published": entry.get("published", ""),
                "thumbnail": thumbs[0]["url"] if thumbs else "",
            }
        )
    return videos


def fetch_videos(channel_id: str) -> list[dict]:
    resp = session.get(RSS_URL.format(channel_id), timeout=TIMEOUT)
    resp.raise_for_status()
    return parse_feed(resp.content)


def is_short(video_id: str) -> bool:
    """Best-effort Shorts check: /shorts/<id> answers 200 for Shorts and redirects otherwise."""
    try:
        resp = session.head(SHORTS_URL.format(video_id), allow_redirects=False, timeout=TIMEOUT)
    except requests.RequestException:
        return False
    return resp.status_code == 200
