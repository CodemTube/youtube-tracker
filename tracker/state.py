"""Remembering which videos were already handled (stored in state.json)."""

from __future__ import annotations

import json
from pathlib import Path

KEEP_PER_CHANNEL = 50


def empty_state() -> dict:
    # seen:     channel ID -> video IDs already handled, newest first
    # resolved: channel page URL -> channel ID (so handles are looked up only once)
    return {"seen": {}, "resolved": {}}


def load_state(path: str | Path) -> dict:
    path = Path(path)
    if not path.exists():
        return empty_state()
    data = json.loads(path.read_text(encoding="utf-8"))
    state = empty_state()
    state["seen"].update(data.get("seen", {}))
    state["resolved"].update(data.get("resolved", {}))
    return state


def save_state(path: str | Path, state: dict) -> None:
    Path(path).write_text(json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
