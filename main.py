"""Entry point: check every channel in config.yaml and send Telegram alerts for new uploads.

Usage:
    python main.py              # real run (needs TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID)
    python main.py --dry-run    # print the messages instead of sending, don't save state
"""

from __future__ import annotations

import argparse
import os
import sys

from tracker import youtube
from tracker.config import ConfigError, load_config
from tracker.core import CheckResult, check_channel
from tracker.notifier import ConsoleNotifier, TelegramNotifier
from tracker.state import load_state, save_state

IN_GITHUB_ACTIONS = os.environ.get("GITHUB_ACTIONS") == "true"


def warn(message: str) -> None:
    # In GitHub Actions this shows up as a yellow annotation on the run page.
    print(f"::warning::{message}" if IN_GITHUB_ACTIONS else f"WARNING: {message}", file=sys.stderr)


def write_summary(results: list[CheckResult], errors: list[tuple[str, str]]) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    lines = ["## YouTube tracker run", "", "| Channel | New | Sent | Skipped | Note |", "|---|---|---|---|---|"]
    for r in results:
        note = "first run: videos memorised" if r.first_run else ""
        lines.append(f"| {r.channel_name} | {r.new} | {r.sent} | {r.skipped} | {note} |")
    for ref, error in errors:
        lines.append(f"| {ref} | – | – | – | ⚠️ {error} |")
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def run(config_path: str, state_path: str, dry_run: bool) -> int:
    try:
        config = load_config(config_path)
    except ConfigError as exc:
        print(f"Config error: {exc}", file=sys.stderr)
        return 1

    if dry_run:
        notifier = ConsoleNotifier(config.language)
    else:
        token = os.environ.get("TELEGRAM_BOT_TOKEN")
        chat_id = os.environ.get("TELEGRAM_CHAT_ID")
        if not token or not chat_id:
            print("Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID (or use --dry-run).", file=sys.stderr)
            return 1
        notifier = TelegramNotifier(token, chat_id, config.language)

    state = load_state(state_path)
    results: list[CheckResult] = []
    errors: list[tuple[str, str]] = []

    for channel in config.channels:
        try:
            channel_id = youtube.resolve_channel_id(channel.ref, state["resolved"])
            result = check_channel(
                channel,
                channel_id,
                state["seen"],
                notifier,
                fetch=youtube.fetch_videos,
                shorts_checker=youtube.is_short,
                include_shorts=config.shorts_allowed(channel),
            )
        except Exception as exc:  # one broken channel must not stop the others
            errors.append((channel.ref, str(exc)))
            warn(f"{channel.ref}: {exc}")
            continue
        results.append(result)
        status = "first run, videos memorised" if result.first_run else f"{result.sent} sent, {result.skipped} skipped"
        print(f"[{result.channel_name}] {status}")

    if not dry_run:
        save_state(state_path, state)
    write_summary(results, errors)

    total = sum(r.sent for r in results)
    print(f"Done: {total} notification(s) sent, {len(errors)} channel error(s).")
    # Fail the run only when nothing worked, so a single bad channel doesn't spam failure emails.
    return 1 if errors and not results else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Telegram alerts for new YouTube uploads.")
    parser.add_argument("--config", default="config.yaml", help="path to config.yaml")
    parser.add_argument("--state", default="state.json", help="path to the state file")
    parser.add_argument("--dry-run", action="store_true", help="print messages instead of sending them")
    args = parser.parse_args()
    return run(args.config, args.state, args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
