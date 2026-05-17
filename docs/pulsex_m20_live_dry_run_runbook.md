# PulseX M20 — live-market dry-run runbook and operator checklist

## Purpose

This document is a **practical operator runbook** for validating PulseX **during live market hours**, using the existing HTTP polling + snapshot/chart path. Use it **before** adding websocket streaming, options/OI layers, or automation.

**Scope:** observation and pass/fail checks only. This increment does not change product behavior.

---

## Preconditions

- You have a **non-production** mindset: dry-run means **watch and verify**, not trade.
- Repo root is your working directory for backend commands unless noted otherwise.
- You know whether you are in **mock** live loop or **Kite** live loop (`SNAPSHOT_PROVIDER_MODE`). See `docs/pulsex_m17_live_kite_path.md`.

---

## 1. Startup steps (in order)

### 1.1 Refresh Kite token (Kite mode only)

If `SNAPSHOT_PROVIDER_MODE=kite` (or you rely on Kite quotes):

1. Validate current token:

   ```powershell
   python scripts/kite_validate_token.py
   ```

2. If output is **INVALID**, run the daily login flow per `docs/kite_auth.md`:

   ```powershell
   python scripts/kite_auth_login.py
   ```

   Complete browser login, paste `request_token` at the prompt, then re-run `kite_validate_token.py` until **VALID**.

For **mock** live loop, token refresh is not required for ticks, but keeping a valid token avoids confusion if you switch modes mid-session.

### 1.2 Start backend (FastAPI, not static `http.server`)

From **repository root**:

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Mock live loop** (safe local ticks):

```powershell
$env:SNAPSHOT_PROVIDER_MODE="mock"
$env:PULSEX_ENABLE_LIVE_LOOP="1"
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Kite live loop**:

```powershell
$env:SNAPSHOT_PROVIDER_MODE="kite"
$env:PULSEX_ENABLE_LIVE_LOOP="1"
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

See also `docs/backend_run.md` — **do not** use `python -m http.server` for `/api/*` verification.

### 1.3 Start frontend

From `frontend/`:

```powershell
cd frontend
npm install   # if needed
npm run dev
```

Open the URL printed by Vite (often `http://localhost:5173`). Switch UI to **LIVE** when validating live endpoints.

### 1.4 Confirm live-status card (UI)

In **LIVE** mode, confirm the live runner status card renders and updates on its polling cadence (see `docs/pulsex_m19_live_status_ui.md`).

- Expect **LIVE OK** when runner is up, data not stale, and fetch succeeds.
- **STALE**, **STOPPED**, **ERROR**, or **UNAVAILABLE** are documented states — note which you see for the session log.

### 1.5 Confirm `GET /api/pulsex/latest`

Browser or CLI:

- `http://127.0.0.1:8000/api/pulsex/latest`

Expect JSON (not `File not found`). Shape is described in API tests and prior milestone docs; `available: true` with snapshot `data` when `logs/pulsex/latest_snapshot.json` is present and readable.

### 1.6 Confirm `GET /api/pulsex/chart`

- `http://127.0.0.1:8000/api/pulsex/chart`

Expect JSON chart payload (candles + overlays/markers per current schema). Cross-check that the dashboard chart in LIVE mode matches this contract (`docs/pulsex_m4_chart_payload.md` and follow-on M5–M16 docs).

### 1.7 Confirm `GET /api/pulsex/live-status`

- `http://127.0.0.1:8000/api/pulsex/live-status`

Read-only health envelope (`docs/pulsex_m18_live_status.md`). Confirm fields such as `running`, tick/candle counters, `stale_data`, and `live_last_error` align with what you observe in the UI card.

---

## 2. Validation checklist (market session)

Work through these while the session is active. Tick **Pass** only when the observation matches intent; otherwise record under failures (section 3).

| # | Check | Pass criteria (operator view) |
|---|--------|--------------------------------|
| 1 | **Live ticks increasing** | `/api/pulsex/live-status` shows `live_ticks_seen` increasing over time when market is open and source is healthy; `live_tick_age_seconds` stays reasonable. |
| 2 | **Sealed candles increasing** | `live_sealed_candles_seen` increases as new 1m candles seal; `last_candle_time` advances. |
| 3 | **Chart candles updating** | Chart last candle time/price updates across polls; visible series not frozen while status is LIVE OK. |
| 4 | **VWAP / EMA visible** | Overlay lines present and plausible vs price action (`docs/pulsex_m5_chart_overlays.md`). |
| 5 | **HH / HL / LH / LL** | Swing labels appear when enough history exists (`docs/pulsex_m9_structure_foundation.md`, `docs/pulsex_m10_structure_rendering.md`). |
| 6 | **BOS / CHoCH** | Transition markers only when structurally valid (`docs/pulsex_m11_bos_choch.md`, `docs/pulsex_m12_transition_rendering.md`). |
| 7 | **Zones** | Supply/demand zones render per contract (`docs/pulsex_m13_zones.md`, `docs/pulsex_m14_zone_rendering.md`). |
| 8 | **Liquidity sweeps** | Sweeps visible only on plausible wick + reclaim/rejection scenarios (`docs/pulsex_m15_liquidity_sweeps.md`, `docs/pulsex_m16_liquidity_rendering.md`). |
| 9 | **Decision markers** | Markers align to candle timestamps and current decision; no obvious time skew vs last candle (`docs/pulsex_m7_chart_markers.md`). |

**Checklist categories (summary):** data path health → chart core → structure → zones → liquidity → decision alignment.

---

## 3. Failure checklist (symptoms and what to verify)

| Symptom | First checks |
|--------|----------------|
| **Stale live data** | `stale_data` true on `/api/pulsex/live-status`; compare `last_tick_time` vs clock; verify Kite session / network; review `live_last_error`. |
| **No candles** | Chart empty or flat; confirm sealed counter stuck; inspect snapshot diagnostics and backend logs for aggregator/runner errors. |
| **Chart falls back to mock** | Compare LIVE chart network calls to `/api/pulsex/chart`; verify envelope `available` and chart `source` fields; confirm backend wrote `latest_chart.json` if that is your source of truth. |
| **Snapshot exists but chart missing** | Open `/api/pulsex/latest` vs `/api/pulsex/chart`; inspect `logs/pulsex/latest_chart.json` presence and JSON validity. |
| **Kite token expired** | `kite_validate_token.py` → INVALID; refresh via `kite_auth_login.py` (`docs/kite_auth.md`). |
| **Duplicate markers** | Visual audit: same decision/time duplicated; compare `markers[]` in chart payload for duplicates or overlapping history bounds (`docs/pulsex_m8_chart_marker_history.md`). |
| **Too many markers / zones clutter** | Note density on chart; capture payload excerpt; tune is a **follow-up engineering** task (not during dry-run). |

---

## 4. Logging and diagnostic commands

Run from **repository root** unless noted.

**Token**

```powershell
python scripts/kite_validate_token.py
```

**Backend health**

```powershell
python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/').read().decode())"
```

**Latest snapshot API**

```powershell
python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/api/pulsex/latest').read().decode()[:2000])"
```

**Chart API (truncate if large)**

```powershell
python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/api/pulsex/chart').read().decode()[:2000])"
```

**Live status**

```powershell
python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/api/pulsex/live-status').read().decode())"
```

**Artifact files**

```powershell
Get-Item logs\pulsex\latest_snapshot.json, logs\pulsex\latest_chart.json -ErrorAction SilentlyContinue | Format-Table Name, Length, LastWriteTime
```

**Regression suite (when you have time outside market)**

```powershell
python -m pytest -q
```

---

## 5. Screenshots and logs to capture after the test

Capture enough context that someone else can replay your conclusion:

1. **Browser:** full-page screenshot of dashboard in **LIVE** (status card + chart visible).
2. **Network:** one HAR export or screenshots of successful `latest`, `chart`, `live-status` responses (redact tokens if any appear in devtools).
3. **CLI:** text snippet of `kite_validate_token.py` result for the session.
4. **Files:** last modified times and sizes for `logs/pulsex/latest_snapshot.json` and `logs/pulsex/latest_chart.json`.
5. **Notes:** start/end time (IST), symbol/instrument, `SNAPSHOT_PROVIDER_MODE`, and any `live_last_error` strings observed.

---

## 6. Pass / fail criteria

**Pass (session level)**

- Backend is FastAPI on port 8000; `/`, `/api/pulsex/latest`, `/api/pulsex/chart`, `/api/pulsex/live-status` all return JSON (no static-server 404).
- Live status shows `running: true` for the duration of the intended live loop test (or documented expected state for mock).
- During an active window, tick and sealed-candle counters move in the right direction at least once.
- Chart updates in LIVE and overlays/structure/liquidity/decision visuals match the checklist at a **reasonable** density (subjective — document if borderline).

**Fail**

- Any required endpoint unavailable or repeatedly erroring.
- Counters frozen while market is open and source should be live (unless documented maintenance).
- Chart mock fallback when LIVE was expected, without an agreed operator reason.
- Stale flag persistent beyond an agreed tolerance for your symbol and threshold settings.

Record **Pass** or **Fail** with one paragraph of evidence and links to artifacts from section 5.

---

## 7. Next-step decision tree (after M20)

Use outcomes to choose engineering priority **before** new transport or asset classes:

| Observation | Suggested direction |
|---------------|---------------------|
| Live polling stable; UI and APIs healthy for full session | **Websocket upgrade later** — reduce poll overhead once correctness is proven. |
| Visual markers noisy or contradictory vs price | **Tune structure / liquidity** detection or rendering bounds before adding more layers. |
| Chart stable; structure and liquidity acceptable | **Options / OI layer** can be planned as a separate milestone with its own dry-run. |
| Data frequently stale or runner errors | **Fix live runner / source path first** — do not stack features on an unstable feed. |

---

## 8. Related documentation

| Topic | Doc |
|--------|-----|
| M0–M1 pipeline index | `docs/pulsex_m0_m1_pipeline.md` |
| Live Kite path | `docs/pulsex_m17_live_kite_path.md` |
| Live status API | `docs/pulsex_m18_live_status.md` |
| Live status UI | `docs/pulsex_m19_live_status_ui.md` |
| Backend run | `docs/backend_run.md` |
| Kite auth | `docs/kite_auth.md` |

---

## 9. Explicit non-goals (M20)

- No code changes as part of M20.
- No new automated tests in M20.
- No websocket implementation.
- No options/OI implementation.
- No trading automation or execution hooks.
