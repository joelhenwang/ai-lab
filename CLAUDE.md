# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

A workspace that orchestrates three git submodules into a fully autonomous virtual LLM lab:

- **auto-llm-researcher** — upstream discovery: ingests arXiv, scores/synthesizes candidates, exports handoff JSON
- **auto-llm-innovator** — downstream execution: accepts handoff bundles, compiles DesignIR, runs staged experiments (smoke → small → full)
- **deer-flow** — persistent orchestration operator (ByteDance): coordinates the end-to-end loop via `lab_*` tools and a virtual-lab skill

Submodules may not be checked out locally. Use `git submodule update --init` to populate them.

## Architecture

### Three-Tier Flow

Researcher discovers and ranks candidates → exports handoff JSON → Innovator accepts bundle and runs staged experiments → Deer Flow orchestrates the full loop, owns recovery state and operator summaries.

### Cross-Repo Handoff Contract

The only structured boundary between repos:
- Researcher writes: `auto-llm-researcher/outputs/handoffs/<artifact_id>.json`
- Innovator reads: `innovator submit --bundle-file /path/to/handoff.json`

Do not invent new cross-repo bundle formats. This contract is intentional.

### Source of Truth Ownership

Each repo owns its own durable state — Deer Flow must not replace researcher SQLite or innovator run ledgers. Deer Flow owns only orchestration metadata (candidate→handoff→idea linkage, loop status, staged report paths, next intended action).

### Key Design Decisions

- CLI-first and repo-native; Deer Flow orchestrates but doesn't absorb internal state
- Folder-based artifact persistence (ideas as directories, not DB rows)
- Hard gates are limited to state/budget integrity only (missing state, duplicate runs, ceilings); candidate quality and promotion judgment are left to agents
- `lab` tools return normalized machine-readable output (operation, status, entity id, summary, artifact paths, workflow state, next actions, policy signals)

## Commands

### Bootstrap & Validation

```bash
# One canonical readiness entrypoint
python3 scripts/bootstrap_virtual_lab_env.py
python3 scripts/bootstrap_virtual_lab_env.py --verify-only --format json

# Layered validation (fast → acceptance → all)
python3 scripts/validate_virtual_lab.py --layer fast
python3 scripts/validate_virtual_lab.py --layer acceptance
python3 scripts/validate_virtual_lab.py --layer all --format json
```

Validation layers: `fast` = environment + repo-local contracts; `acceptance` = cross-repo full-loop; `all` = extended artifact/report staging.

### Environment

- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` is set by the validation suite to isolate from machine-level pytest plugins
- `PYTHONPATH=src` is used when running researcher/innovator tests

## Key Documentation

- `ORCHESTRATION.md` — architecture, role definitions, operating model, handoff contract
- `PLAN.md` — implementation roadmap (7 workstreams toward full autonomy)
- `TODO.md` — workspace autonomy backlog with sequencing rationale
- `VALIDATION_MATRIX.md` — six validation layers with canonical test paths
- `PROJECT_ANALYSIS_OVERVIEW.md` — deep technical reference for each subproject

## Implementation Status

Phases 1-2 (environment bootstrap, autonomous candidate review) are largely complete. Phases 3-7 (light-gate policy, orchestration ledger, daemon/scheduler, operator summaries, full-loop acceptance) are pending. See `TODO.md` for ordered workstreams.
