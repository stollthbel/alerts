"""Inbound alert schema.

This is the contract between the Pine indicator (which builds the JSON via
`alert()`) and the relay. Only `secret` and `symbol` are required so the same
endpoint accepts a bare BRKR MITI ping or the full confluence payload
(PO3 bias + OTE zone + std-dev target ladder).
"""
from __future__ import annotations

from pydantic import BaseModel


class Alert(BaseModel):
    # --- identity / auth ---
    secret: str
    setup: str = "BRKR_MITI"          # BRKR_MITI | PO3
    stage: str = "SETUP"              # SETUP | ENTRY
    symbol: str
    corr: str | None = None           # correlated symbol used for the SMT
    side: str | None = None           # BUY | SELL
    tf: str | None = None             # timeframe label, e.g. "5"

    # --- prices ---
    price: float | None = None
    entry: float | None = None
    stop: float | None = None
    risk_pts: float | None = None

    # --- 4hr Power-of-Three bias ---
    po3_bias: str | None = None       # BULL | BEAR | NONE
    po3_aligned: bool | None = None   # does this setup agree with the 4hr bias?

    # --- OTE (Optimal Trade Entry) zone ---
    in_ote: bool | None = None
    ote_low: float | None = None      # 0.62 retr.
    ote_high: float | None = None     # 0.786 retr.
    ote_705: float | None = None      # 0.705 sweet spot

    # --- standard-deviation projection ladder (flattened for easy Pine build) ---
    t_2: float | None = None
    t_25: float | None = None
    t_3: float | None = None
    t_325: float | None = None
    t_4: float | None = None

    time: str | None = None
