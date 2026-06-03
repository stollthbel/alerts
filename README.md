# BRKR MITI → Discord Alerts

Alert-only system that pings a Discord channel every time the **BRKR MITI** setup
forms on **MNQ** (Micro Nasdaq), so you can execute manually on Tradovate. No
auto-trading, no broker API.

The model is layered confluence:

- **BRKR MITI** — an **SMT divergence** between two correlated assets (MNQ vs **MES**):
  one forms a **Breaker** block (Accumulation → Manipulation/sweep → Distribution),
  the correlated one forms a **Mitigation** block (no sweep). SMT = one asset fails
  to take the same high/low the other did.
- **4hr PO3** (Power of Three) — higher-timeframe Accumulation/Manipulation/Distribution
  bias used to filter setups (only trade in line with the 4hr bias by default).
- **OTE** (Optimal Trade Entry) — the 0.62 / **0.705** / 0.786 retracement zone used to
  refine the entry.
- **Std-dev targets** — projection ladder (−2 / −2.5 / −3 / −3.25 / −4) from the
  manipulation leg, used as targets and reaction zones. Fixed **12.5-pt** stop on MNQ.

```
TradingView MNQ chart
  └─ Pine indicator  pine/brkr_miti.pine
       ├─ detects MNQ structure + pulls MES (request.security) for the SMT
       ├─ 4hr PO3 bias filter, OTE zone, std-dev ladder
       └─ alert()  → JSON webhook (with shared secret)
            ▼  HTTPS POST
FastAPI relay  relay/   (deploy on Fly/Railway/VPS — NOT the ephemeral Claude container)
       ├─ verify shared secret (constant-time)   → 401 if wrong
       ├─ validate payload                        → 400 if malformed
       └─ build Discord embed → POST to Discord webhook
            ▼
Discord channel  → you read the alert → execute on Tradovate manually
```

## Repo layout

```
pine/brkr_miti.pine        Pine v6 detector + alert (the core signal logic)
relay/                     FastAPI relay (verify secret → Discord embed)
  app.py  config.py  models.py  discord_client.py
  requirements.txt  requirements-dev.txt  tests/
samples/tv_payload.sample.json   example inbound alert body
scripts/send_test_payload.sh     curl a sample at a running relay
Dockerfile                 portable deploy image
.env.example               NON-secret config only
```

## 1. TradingView (the signal)

> Webhook alerts require a **paid TradingView plan** (Essential tier is enough — you
> only need a few alerts).

1. Open an **MNQ** chart, **Pine Editor** → paste `pine/brkr_miti.pine` → **Add to chart**.
2. In the indicator settings, set:
   - **Correlated symbol** = `CME_MINI:MES1!` (the SMT pair).
   - **Shared secret** = a long random string (you'll reuse it in the relay env).
   - Timeframe knobs (`Pivot bars`, `Raid lookback`) and toggles
     (`4hr PO3 hard-filter`, `Entry must tag OTE`) — tune with **Bar Replay**.
   - **Alert on**: `Setup` (use on your 15m bias chart), `Entry` (use on 1m), or `Both` (5m).
3. Create one alert per chart/timeframe (1m / 5m / 15m):
   - **Condition** = the indicator → **"Any alert() function call"**.
   - **Notifications → Webhook URL** = `https://<your-relay-host>/tv`.
   - Leave the message box at its default — the JSON is built inside the script.

The script emits, e.g.:

```json
{"secret":"...","setup":"BRKR_MITI","stage":"ENTRY","symbol":"MNQ1!","corr":"CME_MINI:MES1!",
 "side":"SELL","tf":"5","price":19841.5,"entry":19850.25,"stop":19862.75,"risk_pts":12.5,
 "po3_bias":"BEAR","po3_aligned":true,"in_ote":true,"ote_low":19845.0,"ote_high":19858.0,
 "ote_705":19851.5,"t_2":19788.0,"t_25":19775.0,"t_3":19762.0,"t_325":19755.0,"t_4":19736.0,
 "time":"2026-06-02 14:30:00"}
```

## 2. Discord (the destination)

Server Settings → **Integrations → Webhooks → New Webhook** → pick the channel →
**Copy Webhook URL**. That URL is a secret — it goes in the relay's env, never in git.

## 3. Relay (deploy it somewhere persistent)

The relay must run 24/7 on a public host. Two env vars are required (secrets):

| Env var | What |
| --- | --- |
| `SHARED_SECRET` | must match the Pine `Shared secret` input |
| `DISCORD_WEBHOOK_URL` | the Discord webhook URL from step 2 |

Non-secret config (username, embed colors, port) lives in `.env.example`.

**Run locally:**
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r relay/requirements-dev.txt
SHARED_SECRET=dev-secret DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/XXX/YYY \
  uvicorn relay.app:app --host 0.0.0.0 --port 8080
```

**Docker / PaaS:** `docker build -t brkr-miti . && docker run -p 8080:8080 -e SHARED_SECRET=... -e DISCORD_WEBHOOK_URL=... brkr-miti`.
On Fly.io / Railway / Render, set the two secrets in the platform's secret store and
expose port 8080. TradingView then posts to `https://<host>/tv`.

Endpoints: `POST /tv` (the webhook) and `GET /healthz`.

## 4. Test it

```bash
. .venv/bin/activate
pytest relay/tests -q                       # secret/validation + embed logic (no network)

# end-to-end against your real Discord webhook:
SHARED_SECRET=dev-secret DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/XXX/YYY \
  uvicorn relay.app:app --port 8080 &
SHARED_SECRET=dev-secret ./scripts/send_test_payload.sh     # → embed appears in Discord
```

Then validate the **signal** itself in TradingView with **Bar Replay**: step through
sessions where you know setups occurred and confirm the boxes/levels match your read;
tune the inputs.

## Secret hygiene

- `SHARED_SECRET` and `DISCORD_WEBHOOK_URL` live **only** in the host's env and the Pine
  indicator settings — never committed. `.env` is git-ignored; `.env.example` holds
  non-secret config only.
- The relay verifies the secret with a constant-time compare and drops anything that
  doesn't match (401), so your Discord URL is never exposed to TradingView.

## Caveats

- **Heuristic detection.** The discretionary BRKR MITI concept is approximated with
  deterministic rules — expect false positives/negatives and a tuning loop. Alert-assist,
  not ground truth.
- **Repaint / latency.** Pivots confirm `pivRight` bars late and alerts fire on bar close,
  so there's inherent lag before you can act.
- **Std-dev / OTE math** are parameterized; verify the −2…−4 ladder and OTE levels against
  your own TradingView tools and adjust the inputs to match.

## Dev environment note

A `.claude/` SessionStart hook (auto venv + `pip install` on web sessions) was intended
but not added — the environment blocks an agent from writing its own startup config
without explicit approval. Bootstrap manually instead:

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r relay/requirements-dev.txt
```
