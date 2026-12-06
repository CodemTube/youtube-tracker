"""The tracking logic for one channel, kept free of network code so it is easy to test."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Protocol

from .config import ChannelConfig
from .state import KEEP_PER_CHANNEL


class Notifier(Protocol):
    def send(self, video: dict) -> None: ...


@dataclass
class CheckResult:
    channel_id: str
    channel_name: str
    first_run: bool = False
    new: int = 0
    sent: int = 0
    skipped: int = 0


def matches_keywords(title: str, keywords: list[str]) -> bool:
    if not keywords:
        return True
    title = title.lower()
    return any(k.lower() in title for k in keywords)


def check_channel(
    channel: ChannelConfig,
    channel_id: str,
    seen: dict[str, list[str]],
    notifier: Notifier,
    *,
    fetch: Callable[[str], list[dict]],
    shorts_checker: Callable[[str], bool],
    include_shorts: bool,
) -> CheckResult:
    """Notify about new videos of one channel and update `seen` in place.

    - A channel seen for the first time is only memorised, so old videos are not spammed.
    - Videos are processed oldest first; each one is marked as seen right after it is
      handled, so if sending fails midway the rest are retried on the next run.
    """
    videos = fetch(channel_id)
    name = channel.name or (videos[0]["channel"] if videos else channel.ref)
    result = CheckResult(channel_id=channel_id, channel_name=name)

    known = seen.get(channel_id)
    if known is None:
        seen[channel_id] = [v["id"] for v in videos][:KEEP_PER_CHANNEL]
        result.first_run = True
        return result

    new_videos = [v for v in videos if v["id"] not in known]
    result.new = len(new_videos)
    handled: list[str] = []
    try:
        for video in reversed(new_videos):  # oldest first, so messages arrive in order
            video = {**video, "channel": name, "is_short": shorts_checker(video["id"])}
            if (video["is_short"] and not include_shorts) or not matches_keywords(video["title"], channel.keywords):
                result.skipped += 1
            else:
                notifier.send(video)
                result.sent += 1
            handled.append(video["id"])
    finally:
        seen[channel_id] = (list(reversed(handled)) + known)[:KEEP_PER_CHANNEL]
    return result
