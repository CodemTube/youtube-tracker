import pytest

from conftest import make_feed
from tracker import youtube

CID = "UC_x5XG1OV2P6uZZ5FSM9Ttw"


def test_parse_feed():
    videos = youtube.parse_feed(make_feed(["abc"], channel="Chan"))
    assert videos == [
        {
            "id": "abc",
            "title": "Video abc & more",
            "url": "https://www.youtube.com/watch?v=abc",
            "channel": "Chan",
            "published": "2026-12-06T10:00:00+00:00",
            "thumbnail": "https://i.ytimg.com/vi/abc/hqdefault.jpg",
        }
    ]


@pytest.mark.parametrize(
    "ref, expected",
    [
        (CID, ("id", CID)),
        (f"https://www.youtube.com/channel/{CID}", ("id", CID)),
        (f"youtube.com/channel/{CID}/videos", ("id", CID)),
        ("@CodemTube", ("page", "https://www.youtube.com/@CodemTube")),
        ("https://www.youtube.com/@CodemTube/videos?x=1", ("page", "https://www.youtube.com/@CodemTube/videos")),
        ("youtube.com/c/OldName", ("page", "https://youtube.com/c/OldName")),
    ],
)
def test_parse_channel_ref(ref, expected):
    assert youtube.parse_channel_ref(ref) == expected


def test_parse_channel_ref_rejects_garbage():
    with pytest.raises(ValueError):
        youtube.parse_channel_ref("not a channel")


@pytest.mark.parametrize(
    "html",
    [
        f'<link rel="canonical" href="https://www.youtube.com/channel/{CID}">',
        f'..."externalId":"{CID}",...',
        f'..."channelId":"{CID}",...',
    ],
)
def test_extract_channel_id(html):
    assert youtube.extract_channel_id(html) == CID


def test_extract_channel_id_missing():
    assert youtube.extract_channel_id("<html></html>") is None


def test_resolve_uses_cache_without_network(monkeypatch):
    def boom(*_a, **_k):
        raise AssertionError("network should not be used")

    monkeypatch.setattr(youtube.session, "get", boom)
    cache = {"https://www.youtube.com/@codemtube": CID}
    assert youtube.resolve_channel_id("@CodemTube", cache) == CID
    assert youtube.resolve_channel_id(CID, {}) == CID


def test_resolve_fetches_page_and_caches(monkeypatch):
    class Resp:
        text = f'"externalId":"{CID}"'

        def raise_for_status(self):
            pass

    calls = []
    monkeypatch.setattr(youtube.session, "get", lambda url, timeout: calls.append(url) or Resp())
    cache = {}
    assert youtube.resolve_channel_id("@Someone", cache) == CID
    assert calls == ["https://www.youtube.com/@Someone"]
    assert cache == {"https://www.youtube.com/@someone": CID}
