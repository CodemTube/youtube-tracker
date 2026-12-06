import json

import main
from conftest import make_feed
from tracker import youtube

CID = "UC" + "b" * 22


def test_dry_run_end_to_end(tmp_path, monkeypatch, capsys):
    config = tmp_path / "config.yaml"
    config.write_text(f"language: en\nchannels:\n  - {CID}\n  - '@broken'\n", encoding="utf-8")
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"seen": {CID: ["a"]}, "resolved": {}}), encoding="utf-8")

    monkeypatch.setattr(youtube, "fetch_videos", lambda cid: youtube.parse_feed(make_feed(["n", "a"])))
    monkeypatch.setattr(youtube, "is_short", lambda vid: False)

    def broken(ref, cache):
        if ref == "@broken":
            raise ValueError("channel not found")
        return CID

    monkeypatch.setattr(youtube, "resolve_channel_id", broken)
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))

    code = main.run(str(config), str(state), dry_run=True)

    out = capsys.readouterr()
    assert code == 0  # one channel worked, so the run is not a failure
    assert "uploaded a new video" in out.out
    assert "channel not found" in out.err
    assert json.loads(state.read_text())["seen"][CID] == ["a"]  # dry run does not save state
    assert "| Test Channel | 1 | 1 | 0 |" in summary.read_text()


def test_missing_telegram_env(tmp_path, monkeypatch):
    config = tmp_path / "config.yaml"
    config.write_text(f"channels: [{CID}]\n", encoding="utf-8")
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    assert main.run(str(config), str(tmp_path / "s.json"), dry_run=False) == 1
