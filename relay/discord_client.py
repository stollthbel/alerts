"""Turn a validated Alert into a Discord webhook payload and deliver it."""
from __future__ import annotations

import asyncio

import httpx

from .config import Config
from .models import Alert


def _fmt(x: float | None) -> str:
    return "—" if x is None else f"{x:,.2f}"


def _color(alert: Alert, cfg: Config) -> int:
    side = (alert.side or "").upper()
    if side == "BUY":
        return cfg.color_buy
    if side == "SELL":
        return cfg.color_sell
    return cfg.color_setup


def _rr(alert: Alert) -> float | None:
    """Reward:risk to the primary (-2 STDV) target, if computable."""
    if alert.entry is None or alert.stop is None:
        return None
    risk = abs(alert.entry - alert.stop)
    target = alert.t_2 if alert.t_2 is not None else alert.t_25
    if risk == 0 or target is None:
        return None
    return abs(target - alert.entry) / risk


def build_embed(alert: Alert, cfg: Config) -> dict:
    """Build the full Discord webhook payload (username + one rich embed)."""
    fields: list[dict] = []

    if alert.entry is not None:
        fields.append({"name": "Entry", "value": _fmt(alert.entry), "inline": True})
    if alert.stop is not None:
        suffix = f" ({alert.risk_pts:g}pt)" if alert.risk_pts else ""
        fields.append({"name": f"Stop{suffix}", "value": _fmt(alert.stop), "inline": True})

    rr = _rr(alert)
    if rr is not None:
        fields.append({"name": "R:R (→ -2)", "value": f"{rr:.1f}", "inline": True})

    if alert.ote_low is not None and alert.ote_high is not None:
        ote = f"{_fmt(alert.ote_low)}–{_fmt(alert.ote_high)}"
        if alert.ote_705 is not None:
            ote += f"\n0.705: {_fmt(alert.ote_705)}"
        fields.append({"name": "OTE zone", "value": ote, "inline": True})

    ladder = [
        f"{label}: {_fmt(v)}"
        for label, v in (
            ("-2", alert.t_2),
            ("-2.5", alert.t_25),
            ("-3", alert.t_3),
            ("-3.25", alert.t_325),
            ("-4", alert.t_4),
        )
        if v is not None
    ]
    if ladder:
        fields.append({"name": "STD-dev targets", "value": "\n".join(ladder), "inline": True})

    if alert.price is not None:
        fields.append({"name": "Price now", "value": _fmt(alert.price), "inline": True})

    desc: list[str] = []
    if alert.corr:
        desc.append(f"SMT vs `{alert.corr}`")
    if alert.tf:
        desc.append(f"TF {alert.tf}")
    if alert.po3_bias and alert.po3_bias.upper() != "NONE":
        tag = ""
        if alert.po3_aligned is True:
            tag = " ✅ aligned"
        elif alert.po3_aligned is False:
            tag = " ⚠️ against"
        desc.append(f"4hr PO3: {alert.po3_bias}{tag}")
    if alert.in_ote:
        desc.append("📍 in OTE")

    head = " ".join(p for p in (alert.setup, alert.stage, alert.side) if p)
    embed: dict = {
        "title": f"{head} — {alert.symbol}",
        "color": _color(alert, cfg),
        "fields": fields,
        "footer": {"text": "Alert only — execute manually on Tradovate"},
    }
    if desc:
        embed["description"] = " • ".join(desc)

    payload: dict = {"embeds": [embed]}
    if cfg.username:
        payload["username"] = cfg.username
    if cfg.avatar_url:
        payload["avatar_url"] = cfg.avatar_url
    return payload


async def post_to_discord(payload: dict, cfg: Config) -> int:
    """POST the payload to the Discord webhook, honoring a single 429 retry."""
    if not cfg.discord_webhook_url:
        raise RuntimeError("DISCORD_WEBHOOK_URL is not set")

    async with httpx.AsyncClient(timeout=10.0) as client:
        for attempt in range(2):
            resp = await client.post(cfg.discord_webhook_url, json=payload)
            if resp.status_code == 429 and attempt == 0:
                retry_after = float(resp.headers.get("Retry-After", "1") or "1")
                await asyncio.sleep(min(retry_after, 5.0))
                continue
            resp.raise_for_status()
            return resp.status_code
    return 429
