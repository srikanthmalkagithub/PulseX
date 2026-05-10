# PulseX Phase 3 Decision Engine

This document introduces the Phase 3 decision layer scaffold for PulseX.

## Purpose

The decision engine is a post-classification layer that consumes:
- `RegimeResult` (Phase 1 context)
- `SetupResult` (Phase 2 context)

and returns a `DecisionResult` contract for future decision workflows.

## Decision Types

- `NO_TRADE`
- `WATCH_BUY`
- `WATCH_SELL`
- `BUY`
- `SELL`

## Current Phase (P3-00)

Phase 3 starts with scaffold-only behavior:
- Decision engine always returns `NO_TRADE`
- Direction is always `NEUTRAL`
- Confidence is always `0`
- Snapshot includes a new `decision` block

Phase 3 starts with NO_TRADE only. No signals are generated yet.
