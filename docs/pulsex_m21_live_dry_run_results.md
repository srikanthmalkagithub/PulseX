# PulseX M21 — live dry-run evidence and lessons learned

**Prompt ID:** NP-M21-001  
**Purpose:** Capture **evidence and lessons learned** from a live market dry-run, using the checklist in [`pulsex_m20_live_dry_run_runbook.md`](pulsex_m20_live_dry_run_runbook.md). This file is a **fill-in template** until an operator completes a session.

**Scope:** documentation only. No code, tests, websocket, options/OI, or automation.

---

## 0. References

| Doc | Role |
|-----|------|
| [`pulsex_m20_live_dry_run_runbook.md`](pulsex_m20_live_dry_run_runbook.md) | Source checklist and procedures |
| [`pulsex_m0_m1_pipeline.md`](pulsex_m0_m1_pipeline.md) | Milestone index and next-step context |

---

## 1. Dry-run session metadata

_Fill after session._

| Field | Placeholder / example |
|--------|------------------------|
| **Date (IST)** | `_YYYY-MM-DD_` |
| **Instrument / symbol** | `_e.g. NIFTY / NSE:NIFTY 50_` |
| **Market session window** | `_e.g. 09:15–15:30 IST; actual observation window:_` |
| **Backend command used** | `_paste full command line, e.g. uvicorn with env vars_` |
| **Frontend command used** | `_e.g. npm run dev from frontend/_` |
| **Live loop env values** | `SNAPSHOT_PROVIDER_MODE=_` / `PULSEX_ENABLE_LIVE_LOOP=_` / other `_` |
| **Kite token validation result** | `_VALID / INVALID / N/A (mock mode)_` — command: `python scripts/kite_validate_token.py` |

**Session owner / reviewer:** `_name or initials_`

---

## 2. API evidence

_Check each endpoint at least once during the session; repeat rows if checked multiple times._

### 2.1 `GET /api/pulsex/latest`

| Field | Value |
|--------|--------|
| **Timestamp checked (IST)** | `_` |
| **Expected result** | JSON; `available: true` with snapshot `data` when artifact present; safe envelope when missing (per runbook). |
| **Actual result** | `_paste key fields or attach path to saved JSON snippet_` |
| **Pass / Fail** | `_PASS / FAIL_` |
| **Notes** | `_` |

### 2.2 `GET /api/pulsex/chart`

| Field | Value |
|--------|--------|
| **Timestamp checked (IST)** | `_` |
| **Expected result** | JSON chart payload; candles + overlays/markers per current schema; not static-server 404. |
| **Actual result** | `_truncate or file path_` |
| **Pass / Fail** | `_PASS / FAIL_` |
| **Notes** | `_` |

### 2.3 `GET /api/pulsex/live-status`

| Field | Value |
|--------|--------|
| **Timestamp checked (IST)** | `_` |
| **Expected result** | JSON envelope; `running`, counters, `stale_data`, `live_last_error` consistent with UI (per M18). |
| **Actual result** | `_` |
| **Pass / Fail** | `_PASS / FAIL_` |
| **Notes** | `_` |

---

## 3. UI evidence

_Store screenshots under a team-agreed folder (e.g. `docs/evidence/m21_YYYY-MM-DD/` — create only if your process allows). Use filenames below as placeholders._

### 3.1 Live-status card

| Field | Value |
|--------|--------|
| **Screenshot filename** | `_e.g. m21_live_status_card.png_` |
| **Expected behavior** | Card visible in LIVE; state matches API (`LIVE OK` / `STALE` / etc. per M19). |
| **Actual behavior** | `_` |
| **Pass / Fail** | `_PASS / FAIL_` |
| **Notes** | `_` |

### 3.2 Chart candles

| Field | Value |
|--------|--------|
| **Screenshot filename** | `_e.g. m21_chart_candles.png_` |
| **Expected behavior** | Candles update during session when live path healthy. |
| **Actual behavior** | `_` |
| **Pass / Fail** | `_PASS / FAIL_` |
| **Notes** | `_` |

### 3.3 VWAP / EMA

| Field | Value |
|--------|--------|
| **Screenshot filename** | `_` |
| **Expected behavior** | Overlays visible and plausible vs price. |
| **Actual behavior** | `_` |
| **Pass / Fail** | `_PASS / FAIL_` |
| **Notes** | `_` |

### 3.4 HH / HL / LH / LL

| Field | Value |
|--------|--------|
| **Screenshot filename** | `_` |
| **Expected behavior** | Labels appear when enough history exists. |
| **Actual behavior** | `_` |
| **Pass / Fail** | `_PASS / FAIL_` |
| **Notes** | `_` |

### 3.5 BOS / CHoCH

| Field | Value |
|--------|--------|
| **Screenshot filename** | `_` |
| **Expected behavior** | Transitions only when structurally valid. |
| **Actual behavior** | `_` |
| **Pass / Fail** | `_PASS / FAIL_` |
| **Notes** | `_` |

### 3.6 Zones

| Field | Value |
|--------|--------|
| **Screenshot filename** | `_` |
| **Expected behavior** | Zones render per contract; readable density. |
| **Actual behavior** | `_` |
| **Pass / Fail** | `_PASS / FAIL_` |
| **Notes** | `_` |

### 3.7 Liquidity sweeps

| Field | Value |
|--------|--------|
| **Screenshot filename** | `_` |
| **Expected behavior** | Sweeps plausible (wick + reclaim/rejection); not spammed. |
| **Actual behavior** | `_` |
| **Pass / Fail** | `_PASS / FAIL_` |
| **Notes** | `_` |

### 3.8 Decision markers

| Field | Value |
|--------|--------|
| **Screenshot filename** | `_` |
| **Expected behavior** | Markers aligned to candles / decision; no obvious time skew. |
| **Actual behavior** | `_` |
| **Pass / Fail** | `_PASS / FAIL_` |
| **Notes** | `_` |

---

## 4. Failure observations

_Use one subsection per issue seen. If none, write **None observed** under each._

### 4.1 Stale live data

- **Observed?** `_Yes / No_`
- **Evidence** | `_screenshot / API snippet / timestamps_`
- **Impact** | `_`

### 4.2 Missing candles

- **Observed?** `_`
- **Evidence** | `_`
- **Impact** | `_`

### 4.3 Mock fallback (chart or data)

- **Observed?** `_`
- **Evidence** | `_`
- **Impact** | `_`

### 4.4 Snapshot / chart mismatch

- **Observed?** `_`
- **Evidence** | `_`
- **Impact** | `_`

### 4.5 Expired Kite token

- **Observed?** `_`
- **Evidence** | `_`
- **Impact** | `_`

### 4.6 Duplicate markers

- **Observed?** `_`
- **Evidence** | `_`
- **Impact** | `_`

### 4.7 Visual clutter (markers / zones)

- **Observed?** `_`
- **Evidence** | `_`
- **Impact** | `_`

---

## 5. Operator verdict

_Select one after reviewing sections 2–4._

| Verdict | When to use |
|---------|----------------|
| **PASS** | All critical APIs and UI checks pass; no blocking failures. |
| **CONDITIONAL PASS** | Minor issues documented; safe to proceed with agreed constraints. |
| **FAIL** | Blocking instability, wrong data path, or safety/regression concerns. |

**Selected verdict:** `_PASS / CONDITIONAL PASS / FAIL_`

**One-paragraph justification:** `_`

---

## 6. Lessons learned

### 6.1 What worked

`_bullets_`

### 6.2 What was noisy

`_bullets_`

### 6.3 What was missing

`_bullets_`

### 6.4 What should not be changed yet

`_e.g. defer WS until stable; defer OI until chart signed off — be specific_`

---

## 7. Next-step decision

_Apply these rules when choosing the next engineering milestone (documentation of intent only here)._

| Rule | Action |
|------|--------|
| Live polling **unstable** | **Fix live runner first** — feed and staleness before new features. |
| Polling **stable** but visuals **noisy** | **Structure / liquidity cleanup** next (detection bounds, rendering density). |
| Chart and visuals **stable** | **Prepare websocket design** later — design doc only until explicitly approved. |
| **Websocket** | **Do not implement** until explicitly approved. |

**Decision for this session:** `_Fix runner / Structure cleanup / WS design prep / Other: _`  

**Rationale (tie to section 4–6):** `_`

---

## 8. Sign-off

| Role | Name | Date |
|------|------|------|
| Operator | `_` | `_` |
| Reviewer (optional) | `_` | `_` |

---

## Revision history

| Version | Date | Author | Notes |
|---------|------|--------|--------|
| 0.1 | `_` | `_` | Template created (NP-M21-001). |
