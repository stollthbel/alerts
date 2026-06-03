"""Runtime configuration for the relay.

Secrets (SHARED_SECRET, DISCORD_WEBHOOK_URL) are read from the process
environment and must be provided by the *host* (Fly/Railway/VPS) — never
committed. Everything else has a safe non-secret default.
"""
from __future__ import annotations

import os
from dataclasses import dataclass


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


@dataclass(frozen=True)
class Config:
    shared_secret: str
    discord_webhook_url: str
    username: str
    avatar_url: str
    color_buy: int
    color_sell: int
    color_setup: int
    log_level: str


def get_config() -> Config:
    """Read config fresh from the environment (cheap; keeps tests simple)."""
    return Config(
        shared_secret=os.environ.get("SHARED_SECRET", ""),
        discord_webhook_url=os.environ.get("DISCORD_WEBHOOK_URL", ""),
        username=os.environ.get("DISCORD_USERNAME", "BRKR MITI Bot"),
        avatar_url=os.environ.get("DISCORD_AVATAR_URL", ""),
        color_buy=_int_env("ALERT_COLOR_BUY", 3066993),     # green
        color_sell=_int_env("ALERT_COLOR_SELL", 15158332),  # red
        color_setup=_int_env("ALERT_COLOR_SETUP", 15844367),  # gold
        log_level=os.environ.get("LOG_LEVEL", "info"),
    )
