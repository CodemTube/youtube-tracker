# YouTube Upload Tracker → Telegram

[![Tests](https://github.com/CodemTube/youtube-tracker/actions/workflows/tests.yml/badge.svg)](https://github.com/CodemTube/youtube-tracker/actions/workflows/tests.yml)
[![Check channels](https://github.com/CodemTube/youtube-tracker/actions/workflows/check.yml/badge.svg)](https://github.com/CodemTube/youtube-tracker/actions/workflows/check.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)

Get a Telegram alert, with thumbnail, a few minutes after any YouTube channel you follow uploads a video.
Built for creators who want to keep an eye on competitors, collaborators or their own channels.

**Runs for free on GitHub Actions** — no server, no YouTube API key, no quota limits.

▶️ **Demo:** [watch the 37-second YouTube Short](https://youtube.com/shorts/rozh-hrfhU8)

## Features

- **Any channel format** — `@handle`, channel URL or `UC…` ID; handles are resolved once and cached
- **Shorts aware** — Shorts are labelled, and can be switched off globally or per channel
- **Keyword filters** — only get alerts for titles that matter (e.g. `python`, `review`)
- **No spam** — a newly added channel is memorised silently; old videos are never sent
- **Reliable** — retries on network errors, respects Telegram rate limits, never loses progress mid-run
- **English or Uzbek messages**
- **Run report** — every run writes a summary table on its GitHub Actions page
- **Tested** — pytest suite runs on every push (Python 3.10 and 3.12)

## How it works

```mermaid
flowchart LR
    A[GitHub Actions<br/>every 15 min] --> B[main.py]
    C[config.yaml] --> B
    B --> D[YouTube RSS feed<br/>per channel]
    D --> E{New video?}
    E -- yes, passes filters --> F[Telegram Bot API]
    E -- no --> G[skip]
    B --> H[(state.json<br/>committed back to repo)]
```

State (`state.json`) lives in the repository itself, so the tracker needs no database either.

## Setup (5 minutes)

1. **Use this repo** — fork it or copy the files into a new public repository.
2. **Create a bot** — message [@BotFather](https://t.me/BotFather), send `/newbot`, copy the token.
3. **Get your chat ID** — send any message to your bot, then open
   `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `chat.id`.
   For a group or channel, add the bot there first.
4. **Add secrets** — repo **Settings → Secrets and variables → Actions → New repository secret**:
   `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
5. **List your channels** in `config.yaml`.
6. **Run it** — **Actions → Check channels → Run workflow**.
   The first run memorises existing videos; alerts start with the next upload.

## Configuration

```yaml
language: en            # en | uz
include_shorts: true    # global default

channels:
  - "@CodemTube"                                   # handle
  - https://www.youtube.com/@SomeCreator           # URL
  - channel: UC_x5XG1OV2P6uZZ5FSM9Ttw              # ID, with options
    name: Google for Developers                    # name shown in alerts
    keywords: [python, ai]                         # only these titles
    include_shorts: false                          # per-channel override
```

## Run locally

```bash
pip install -r requirements-dev.txt
python main.py --dry-run     # prints alerts instead of sending them, state is not saved
pytest -q                    # run the tests
```

For a real local run, set `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` and drop `--dry-run`.

## Project structure

```
main.py               CLI entry point, run summary
tracker/
  config.py           config.yaml loading and validation
  youtube.py          channel resolving, RSS parsing, Shorts detection
  core.py             per-channel tracking logic (pure, fully tested)
  notifier.py         Telegram sending with retries; console notifier for dry runs
  state.py            state.json read/write
tests/                pytest suite
.github/workflows/    scheduled checker + CI
```

## Need something similar?

I build Python automations, YouTube API tools and Telegram/Discord bots for creators.
YouTube: [@CodemTube](https://youtube.com/@CodemTube) · Email: codem.tube@gmail.com

## License

MIT
