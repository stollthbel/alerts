"""FastAPI relay: verify a TradingView webhook, fan it out to Discord."""
from __future__ import annotations

import hmac
import logging

from fastapi import FastAPI, HTTPException, Request
from pydantic import ValidationError

from .config import get_config
from .discord_client import build_embed, post_to_discord
from .models import Alert

logging.basicConfig(level=get_config().log_level.upper())
logger = logging.getLogger("brkrmiti.relay")

app = FastAPI(title="BRKR MITI Relay")


@app.get("/healthz")
async def healthz() -> dict:
    return {"ok": True}


@app.post("/tv")
async def tradingview(request: Request) -> dict:
    cfg = get_config()
    raw = await request.body()

    try:
        alert = Alert.model_validate_json(raw)
    except (ValidationError, ValueError) as exc:
        logger.warning("rejected malformed payload: %s", exc)
        raise HTTPException(status_code=400, detail="invalid payload")

    if not cfg.shared_secret or not hmac.compare_digest(alert.secret, cfg.shared_secret):
        logger.warning("rejected bad secret for %s", alert.symbol)
        raise HTTPException(status_code=401, detail="unauthorized")

    payload = build_embed(alert, cfg)
    status = await post_to_discord(payload, cfg)
    logger.info("delivered %s/%s %s -> discord %s", alert.setup, alert.stage, alert.side, status)
    return {"delivered": True, "discord_status": status}
