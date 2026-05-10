# PulseX M2 — snapshot composer vs writer

## Goals

- **Composition** (`snapshots/composer.py`): pure, deterministic `dict` building from engine outputs; no I/O; unit-testable in isolation.
- **Persistence** (`PulseXSnapshotService`): runs `SetupEngine` / `DecisionEngine`, calls `compose_snapshot`, then `atomic_write_json`.

## Profiles

| Profile   | Contents |
|-----------|----------|
| `full`    | Default. Same top-level contract as pre-M2: `schema_version`, regime fields, `setup`, `decision`. |
| `phase1`  | Regime-focused: same core fields as `full`, **no** `setup` or `decision` keys. |

**Engine evaluation:** `write_latest` runs setup and decision **once** per step, then calls `compose_snapshot` twice (`full` and `phase1`) and **writes both files** (M3). API routes read the appropriate file read-only.

**Replay / pipeline:** `write_latest` returns the **full** payload; the companion phase1 path is derived from the same `output_path` stem (e.g. `dir/foo.json` → `dir/foo_phase1.json`).

## Extension

- New additive snapshot fields: extend `compose_snapshot` / helpers; bump `SNAPSHOT_SCHEMA_VERSION` when breaking consumers.
- Alternative profiles: add literals and branches in `compose_snapshot` only; avoid growing `PulseXSnapshotService` beyond orchestration + write.
