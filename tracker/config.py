"""Loading and validating config.yaml."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

SUPPORTED_LANGUAGES = ("en", "uz")


class ConfigError(ValueError):
    """Raised when config.yaml is missing or invalid."""


@dataclass
class ChannelConfig:
    ref: str                       # @handle, channel URL or UC... channel ID
    name: str | None = None        # display name override for messages
    keywords: list[str] = field(default_factory=list)  # only notify if the title contains one
    include_shorts: bool | None = None                 # None = use the global setting


@dataclass
class Config:
    channels: list[ChannelConfig]
    language: str = "en"
    include_shorts: bool = True

    def shorts_allowed(self, channel: ChannelConfig) -> bool:
        if channel.include_shorts is None:
            return self.include_shorts
        return channel.include_shorts


def _parse_channel(entry: object, index: int) -> ChannelConfig:
    if isinstance(entry, str):
        return ChannelConfig(ref=entry.strip())
    if isinstance(entry, dict):
        ref = entry.get("channel")
        if not isinstance(ref, str) or not ref.strip():
            raise ConfigError(f"channels[{index}]: 'channel' (handle, URL or ID) is required")
        keywords = entry.get("keywords") or []
        if not isinstance(keywords, list) or not all(isinstance(k, str) for k in keywords):
            raise ConfigError(f"channels[{index}]: 'keywords' must be a list of strings")
        include_shorts = entry.get("include_shorts")
        if include_shorts is not None and not isinstance(include_shorts, bool):
            raise ConfigError(f"channels[{index}]: 'include_shorts' must be true or false")
        return ChannelConfig(
            ref=ref.strip(),
            name=entry.get("name"),
            keywords=[k.strip() for k in keywords if k.strip()],
            include_shorts=include_shorts,
        )
    raise ConfigError(f"channels[{index}]: expected a string or a mapping")


def parse_config(data: object) -> Config:
    if not isinstance(data, dict):
        raise ConfigError("config must be a mapping")

    language = data.get("language", "en")
    if language not in SUPPORTED_LANGUAGES:
        raise ConfigError(f"language must be one of {', '.join(SUPPORTED_LANGUAGES)}")

    include_shorts = data.get("include_shorts", True)
    if not isinstance(include_shorts, bool):
        raise ConfigError("include_shorts must be true or false")

    raw_channels = data.get("channels") or []
    if not isinstance(raw_channels, list) or not raw_channels:
        raise ConfigError("add at least one channel under 'channels'")

    channels = [_parse_channel(entry, i) for i, entry in enumerate(raw_channels)]
    return Config(channels=channels, language=language, include_shorts=include_shorts)


def load_config(path: str | Path) -> Config:
    path = Path(path)
    if not path.exists():
        raise ConfigError(f"config file not found: {path}")
    with path.open(encoding="utf-8") as f:
        return parse_config(yaml.safe_load(f))
