"""Sending notifications: Telegram for real runs, the console for --dry-run."""

from __future__ import annotations

import html
import time

import requests

TEMPLATES = {
    "en": {"video": "🎬 <b>{channel}</b> uploaded a new video", "short": "📱 <b>{channel}</b> posted a new Short"},
    "uz": {"video": "🎬 <b>{channel}</b> yangi video joyladi", "short": "📱 <b>{channel}</b> yangi Shorts joyladi"},
}
MAX_ATTEMPTS = 3


def format_message(video: dict, language: str = "en") -> str:
    kind = "short" if video.get("is_short") else "video"
    header = TEMPLATES[language][kind].format(channel=html.escape(video["channel"]))
    url = f"https://youtube.com/shorts/{video['id']}" if video.get("is_short") else video["url"]
    return f"{header}\n\n{html.escape(video['title'])}\n\n{html.escape(url)}"


class TelegramError(RuntimeError):
    pass


class TelegramNotifier:
    def __init__(self, token: str, chat_id: str, language: str = "en", sleep=time.sleep):
        self.api = f"https://api.telegram.org/bot{token}"
        self.chat_id = chat_id
        self.language = language
        self._sleep = sleep

    def send(self, video: dict) -> None:
        text = format_message(video, self.language)
        if video.get("thumbnail"):
            try:
                self._call("sendPhoto", {"photo": video["thumbnail"], "caption": text})
                return
            except TelegramError:
                pass  # e.g. thumbnail not reachable: fall back to a text message
        self._call("sendMessage", {"text": text})

    def _call(self, method: str, payload: dict) -> None:
        data = {"chat_id": self.chat_id, "parse_mode": "HTML", **payload}
        last_error = "unknown error"
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                resp = requests.post(f"{self.api}/{method}", data=data, timeout=20)
            except requests.RequestException as exc:
                last_error = str(exc)
            else:
                if resp.ok:
                    return
                body = _json(resp)
                last_error = body.get("description") or f"HTTP {resp.status_code}"
                if resp.status_code == 429:  # rate limited: Telegram says how long to wait
                    self._sleep(int(body.get("parameters", {}).get("retry_after", 5)))
                    continue
                if 400 <= resp.status_code < 500:
                    break  # bad request / wrong token: retrying will not help
            if attempt < MAX_ATTEMPTS:
                self._sleep(2 ** attempt)
        raise TelegramError(f"{method} failed: {last_error}")


class ConsoleNotifier:
    """Prints messages instead of sending them (used by --dry-run)."""

    def __init__(self, language: str = "en"):
        self.language = language

    def send(self, video: dict) -> None:
        print("----- would send -----")
        print(format_message(video, self.language))


def _json(resp: requests.Response) -> dict:
    try:
        data = resp.json()
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}
