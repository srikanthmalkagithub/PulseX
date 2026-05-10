"""M1: replay and snapshot compatibility after PulsePipeline introduction."""

from __future__ import annotations

import json
from pathlib import Path

from backend.app.pulsex.schema import SNAPSHOT_SCHEMA_VERSION
from backend.app.pulsex.services.pulsex_replay_service import PulseXReplayService

TEST_TMP_DIR = Path("logs/test_tmp")


def test_replay_rows_identical_two_runs_same_csv() -> None:
    """Deterministic replay: two services on the same CSV produce identical row lists."""
    csv_path = TEST_TMP_DIR / "pipeline_compat_sample.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.write_text(
        "\n".join(
            [
                "timestamp,instrument,open,high,low,close,volume",
                "2026-04-24T09:15:00+05:30,NIFTY,100.0,101.0,99.8,100.5,100",
                "2026-04-24T09:16:00+05:30,NIFTY,100.5,101.4,100.4,101.2,120",
                "2026-04-24T09:17:00+05:30,NIFTY,101.2,102.0,101.0,101.8,140",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    out_a = TEST_TMP_DIR / "pipeline_compat_replay_a.json"
    out_b = TEST_TMP_DIR / "pipeline_compat_replay_b.json"
    snap_a = TEST_TMP_DIR / "pipeline_compat_snapshot_a.json"
    snap_b = TEST_TMP_DIR / "pipeline_compat_snapshot_b.json"

    rows_a = PulseXReplayService().run(csv_path=csv_path, output_path=out_a, snapshot_output_path=snap_a)
    rows_b = PulseXReplayService().run(csv_path=csv_path, output_path=out_b, snapshot_output_path=snap_b)

    assert rows_a == rows_b
    assert json.loads(out_a.read_text(encoding="utf-8")) == json.loads(out_b.read_text(encoding="utf-8"))
    assert json.loads(snap_a.read_text(encoding="utf-8")) == json.loads(snap_b.read_text(encoding="utf-8"))


def test_snapshot_includes_schema_version_and_legacy_keys() -> None:
    """Snapshot must expose schema_version plus all pre-M0 top-level blocks."""
    csv_path = TEST_TMP_DIR / "pipeline_schema_sample.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.write_text(
        "\n".join(
            [
                "timestamp,instrument,open,high,low,close,volume",
                "2026-04-24T09:15:00+05:30,NIFTY,100.0,101.0,99.8,100.5,100",
                "2026-04-24T09:16:00+05:30,NIFTY,100.5,101.4,100.4,101.2,120",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    snapshot_path = TEST_TMP_DIR / "pipeline_schema_snapshot.json"
    PulseXReplayService().run(
        csv_path=csv_path,
        output_path=TEST_TMP_DIR / "pipeline_schema_replay.json",
        snapshot_output_path=snapshot_path,
    )
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    assert snapshot.get("schema_version") == SNAPSHOT_SCHEMA_VERSION
    assert {
        "schema_version",
        "timestamp",
        "instrument",
        "close",
        "regime",
        "direction",
        "confidence",
        "scores",
        "reason",
        "diagnostics",
        "setup",
        "decision",
    } <= set(snapshot.keys())
