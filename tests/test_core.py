import pytest

from conftest import RecordingNotifier, make_feed
from tracker.config import ChannelConfig
from tracker.core import check_channel, matches_keywords
from tracker.youtube import parse_feed

CID = "UC" + "a" * 22


def run(feed_ids, seen, notifier, channel=None, shorts=(), include_shorts=True):
    return check_channel(
        channel or ChannelConfig(ref=CID),
        CID,
        seen,
        notifier,
        fetch=lambda _cid: parse_feed(make_feed(feed_ids)),
        shorts_checker=lambda vid: vid in shorts,
        include_shorts=include_shorts,
    )


def test_first_run_memorises_without_notifying(notifier):
    seen = {}
    result = run(["c", "b", "a"], seen, notifier)
    assert result.first_run
    assert notifier.sent == []
    assert seen[CID] == ["c", "b", "a"]


def test_new_videos_sent_oldest_first(notifier):
    seen = {CID: ["b", "a"]}
    result = run(["d", "c", "b", "a"], seen, notifier)
    assert [v["id"] for v in notifier.sent] == ["c", "d"]
    assert result.new == 2 and result.sent == 2
    assert seen[CID][:2] == ["d", "c"]


def test_no_duplicates_on_next_run(notifier):
    seen = {CID: ["b", "a"]}
    run(["c", "b", "a"], seen, notifier)
    run(["c", "b", "a"], seen, notifier)
    assert len(notifier.sent) == 1


def test_shorts_skipped_when_disabled(notifier):
    seen = {CID: ["a"]}
    result = run(["s", "v", "a"], seen, notifier, shorts={"s"}, include_shorts=False)
    assert [v["id"] for v in notifier.sent] == ["v"]
    assert result.skipped == 1
    assert "s" in seen[CID]  # skipped videos are still marked as seen


def test_shorts_flagged_when_enabled(notifier):
    run(["s", "a"], {CID: ["a"]}, notifier, shorts={"s"})
    assert notifier.sent[0]["is_short"] is True


def test_keyword_filter(notifier):
    channel = ChannelConfig(ref=CID, keywords=["V2"])
    result = run(["v1", "v2", "a"], {CID: ["a"]}, notifier, channel=channel)
    assert [v["id"] for v in notifier.sent] == ["v2"]
    assert result.skipped == 1


def test_name_override_used_in_messages(notifier):
    channel = ChannelConfig(ref=CID, name="My Name")
    run(["b", "a"], {CID: ["a"]}, notifier, channel=channel)
    assert notifier.sent[0]["channel"] == "My Name"


def test_failure_midway_keeps_progress():
    notifier = RecordingNotifier(fail_on="c")
    seen = {CID: ["a"]}
    with pytest.raises(RuntimeError):
        run(["d", "c", "b", "a"], seen, notifier)
    # "b" was sent and is remembered; "c" and "d" will be retried next time
    assert seen[CID] == ["b", "a"]
    retry = RecordingNotifier()
    run(["d", "c", "b", "a"], seen, retry)
    assert [v["id"] for v in retry.sent] == ["c", "d"]


@pytest.mark.parametrize(
    "title, keywords, expected",
    [("Python Tutorial", [], True), ("Python Tutorial", ["python"], True), ("Cooking", ["python"], False)],
)
def test_matches_keywords(title, keywords, expected):
    assert matches_keywords(title, keywords) is expected
