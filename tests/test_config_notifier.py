import pytest
import requests

from tracker import notifier as notifier_mod
from tracker.config import ConfigError, parse_config
from tracker.notifier import TelegramError, TelegramNotifier, format_message

VIDEO = {
    "id": "abc",
    "title": "<Tips> & tricks",
    "url": "https://www.youtube.com/watch?v=abc",
    "channel": "A & B",
    "thumbnail": "https://i.ytimg.com/vi/abc/hqdefault.jpg",
}


# ---------- config ----------

def test_config_defaults_and_mixed_entries():
    cfg = parse_config(
        {"channels": ["@one", {"channel": "@two", "name": "Two", "keywords": ["py"], "include_shorts": False}]}
    )
    assert cfg.language == "en" and cfg.include_shorts is True
    assert cfg.channels[0].ref == "@one"
    assert cfg.channels[1].keywords == ["py"]
    assert cfg.shorts_allowed(cfg.channels[0]) is True
    assert cfg.shorts_allowed(cfg.channels[1]) is False


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"channels": []},
        {"channels": [{"name": "no channel key"}]},
        {"channels": ["@x"], "language": "fr"},
        {"channels": [{"channel": "@x", "keywords": "python"}]},
        {"channels": ["@x"], "include_shorts": "yes"},
    ],
)
def test_config_errors(data):
    with pytest.raises(ConfigError):
        parse_config(data)


# ---------- message formatting ----------

def test_format_message_escapes_html():
    text = format_message(VIDEO, "en")
    assert "<b>A &amp; B</b> uploaded a new video" in text
    assert "&lt;Tips&gt; &amp; tricks" in text


def test_format_message_short_uz():
    text = format_message({**VIDEO, "is_short": True}, "uz")
    assert "yangi Shorts joyladi" in text
    assert "https://youtube.com/shorts/abc" in text


# ---------- Telegram sending ----------

class FakeResp:
    def __init__(self, status, body=None):
        self.status_code = status
        self.ok = 200 <= status < 300
        self._body = body or {}

    def json(self):
        return self._body


def test_photo_falls_back_to_text(monkeypatch):
    calls = []

    def post(url, data, timeout):
        calls.append(url.rsplit("/", 1)[1])
        return FakeResp(400, {"description": "bad photo"}) if url.endswith("sendPhoto") else FakeResp(200)

    monkeypatch.setattr(notifier_mod.requests, "post", post)
    TelegramNotifier("t", "1", sleep=lambda s: None).send(VIDEO)
    assert calls == ["sendPhoto", "sendMessage"]


def test_rate_limit_waits_and_retries(monkeypatch):
    responses = [FakeResp(429, {"parameters": {"retry_after": 7}}), FakeResp(200)]
    monkeypatch.setattr(notifier_mod.requests, "post", lambda *a, **k: responses.pop(0))
    slept = []
    TelegramNotifier("t", "1", sleep=slept.append).send({**VIDEO, "thumbnail": ""})
    assert slept == [7]


def test_network_errors_retry_then_raise(monkeypatch):
    def post(*_a, **_k):
        raise requests.ConnectionError("offline")

    monkeypatch.setattr(notifier_mod.requests, "post", post)
    slept = []
    with pytest.raises(TelegramError):
        TelegramNotifier("t", "1", sleep=slept.append).send({**VIDEO, "thumbnail": ""})
    assert slept == [2, 4]
