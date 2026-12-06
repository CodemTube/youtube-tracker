import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def make_feed(video_ids, channel="Test Channel"):
    """Build a minimal YouTube RSS feed for the given video IDs (newest first)."""
    entries = "".join(
        f"""
  <entry>
    <yt:videoId>{vid}</yt:videoId>
    <title>Video {vid} &amp; more</title>
    <link rel="alternate" href="https://www.youtube.com/watch?v={vid}"/>
    <author><name>{channel}</name></author>
    <published>2026-12-06T10:00:00+00:00</published>
    <media:group>
      <media:thumbnail url="https://i.ytimg.com/vi/{vid}/hqdefault.jpg" width="480" height="360"/>
    </media:group>
  </entry>"""
        for vid in video_ids
    )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns:yt="http://www.youtube.com/xml/schemas/2015"
      xmlns:media="http://search.yahoo.com/mrss/"
      xmlns="http://www.w3.org/2005/Atom">{entries}
</feed>"""


class RecordingNotifier:
    def __init__(self, fail_on=None):
        self.sent = []
        self.fail_on = fail_on

    def send(self, video):
        if video["id"] == self.fail_on:
            raise RuntimeError("telegram down")
        self.sent.append(video)


@pytest.fixture
def notifier():
    return RecordingNotifier()
