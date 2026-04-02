# Project Analysis Overview

This document is a working reference for agents studying the `Virtual-Agentic-LLM-Lab` workspace. It summarizes the three repositories present in the project, how they relate, where their core logic lives, what appears mature versus scaffolded, and which source files are the best entry points for deeper study.

Repos in this workspace:

1. `auto-llm-innovator`
2. `auto-llm-researcher`
3. `deer-flow`

The first two appear to be focused, domain-specific projects created around autonomous LLM research and experiment generation. The third, `deer-flow`, is a much larger general-purpose agent harness from ByteDance and likely serves as a conceptual or practical substrate for more capable orchestration.

---

## Executive Summary

At a high level, the three repos line up into a plausible pipeline:

1. `auto-llm-researcher` discovers, synthesizes, reviews, and hands off research directions.
2. `auto-llm-innovator` converts a chosen idea into a structured experiment bundle with tracked attempts and phase outputs.
3. `deer-flow` provides a full agent runtime with subagents, sandboxes, skills, memory, and a web UI that could host richer versions of workflows like the two smaller repos.

Maturity snapshot:

- Workspace-wide view: autonomy foundations are implemented, but full autonomy is not yet complete.
- `auto-llm-researcher`: the clearest end-to-end product loop and the most ready upstream substrate for an autonomous lab.
- `auto-llm-innovator`: a substantial experiment framework with deterministic runtime, validation, repair, and tracking, though still narrower and more synthetic than a production ML platform.
- `deer-flow`: the most mature engineering system by far, and now the practical home for the workspace control plane.

Verification snapshot:

- `auto-llm-innovator`: current repo state shows broad test coverage across CLI, lifecycle, generation, preflight, repair, evaluation, ranking, planning, datasets, and lineage; the old `16 passed` snapshot is stale.
- `auto-llm-researcher`: current repo state no longer depends on manually exporting `PYTHONPATH=src`; focused verification passed under `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest`, and the repo now has explicit coverage for pipeline stats, candidate lifecycle, CLI health, daemon heartbeat, and OpenCode lock behavior.
- `deer-flow`: verification now has a workspace-level layered runner at `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/scripts/validate_virtual_lab.py`, a bootstrap helper at `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/scripts/bootstrap_virtual_lab_env.py`, and a validation inventory in `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/VALIDATION_MATRIX.md`; the current local blocker is specifically Deer Flow's `uv`-managed backend environment, where the shell still lacks `uv` and only exposes global `pydantic` v1 while Deer Flow expects `pydantic` v2 APIs.

Current blockers for full autonomy:

- Deer Flow environment bootstrap is not yet boring enough on a fresh machine
- candidate approval and phase-promotion authority still need to move from manual or strict-policy flow to agent-owned flow
- Deer Flow still needs a small orchestration ledger for linkage, heartbeat, and resume-safe recovery
- scheduler and daemon behavior are not yet the default operating path for the full loop
- operator summaries still need to become more agent-facing and recovery-oriented

---

## Workspace-Level Interpretation

The workspace is not just a set of unrelated repos. The three projects share a theme:

- autonomous LLM-assisted research and experimentation
- constrained small-model experimentation
- orchestration around agents and skills
- reproducibility through saved artifacts, prompts, and run state

There is also a practical pattern:

- the two smaller repos are Python-first and relatively compact
- `deer-flow` is a large platform with Python backend plus Next.js frontend
- the smaller repos look purpose-built for a specific experimental workflow
- `deer-flow` looks like the generalized runtime that could eventually absorb or host similar workflows

For another agent studying this workspace, it is useful to think in two layers:

- domain workflows: `auto-llm-researcher`, `auto-llm-innovator`
- runtime platform: `deer-flow`

It is also useful to think in two maturity levels:

- implemented foundation: preserved handoff contract, lab tools, bounded autonomous loop, validation runner
- remaining autonomy work: authority expansion, light-gate policy, orchestration continuity, scheduling, and recovery

---

## Repo 1: auto-llm-innovator

Remote:

- `https://github.com/joelhenwang/llm-innovation-builder`

Purpose from repo behavior:

- accept either a free-text LLM model idea or a structured upstream researcher bundle
- normalize intake into a handoff artifact and compile a richer internal `DesignIR`
- generate a deterministic per-idea multi-file package plus compatibility entrypoints
- run resource-aware, dataset-aware, phase-based attempts with preflight gating
- classify and repair certain failures with bounded deterministic retries
- record prompts, skill activation, lineage, evaluation, ranking, comparisons, and reports

This repo is best understood as an experiment factory and run ledger with a meaningful shared runtime and validation stack, not as a full real-world training platform.

### Core Entry Points

CLI:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/cli.py`

Primary orchestration engine:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/orchestration/engine.py`

Structured intake:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/handoff/`

Internal planning representation:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/design_ir/`

Generated package entry point:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/generation/__init__.py`

Shared runtime semantics:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/runtime/`

Preflight validation:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/validation/preflight.py`

Repair loop:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/repair/`

Evaluation and comparison:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/evaluation/runner.py`

Resource planning:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/planning/admission.py`

Dataset planning:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/datasets/planner.py`

Lineage and ranking:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/tracking/manifests.py`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/tracking/ranking.py`

Skill policy and routing:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/skills/registry.py`

Originality logic:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/idea_spec/originality.py`

Training execution hook:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/training/runner.py`

### How the Lifecycle Works

The key class is `InnovatorEngine`.

On `submit(...)`, the engine:

- allocates a new `idea-XXXX` directory
- creates subfolders like `artifacts/`, `runs/`, `config/`, `notes/`, `reports/`, `orchestration/`
- accepts either free-text input or a structured bundle file
- writes `handoff_bundle.json` as the intake boundary
- compiles and validates `design_ir.json`
- projects `DesignIR` into `idea_spec.json` for downstream compatibility
- runs an originality review
- writes:
  - `handoff_bundle.json`
  - `design_ir.json`
  - `idea_spec.json`
  - `originality_review.json`
  - `environment.json`
  - `opencode_preview.json`
  - `orchestration/agents.json`
  - `orchestration/skills.json`
  - `orchestration/skill-decisions.md`
  - `notes/design.md`
  - `notes/orchestration.md`
  - generated `package/` contents
  - `train.py`, `eval.py`
  - `generation_manifest.json`
  - per-phase JSON configs
  - initial `status.json`

Source:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/orchestration/engine.py`

On `run(...)`, the engine:

- validates the idea exists
- blocks execution if originality failed
- allocates a new `attempt-XXXX`
- records planner prompt previews for OpenCode
- performs per-phase resource planning and writes `resource-plan.json`
- performs per-phase dataset planning and writes `dataset-plan.json`
- writes `resolved-config.json` for the runtime-consumable phase config
- executes one or more phases via `execute_phase(...)`
- gates each phase with preflight validation
- performs bounded deterministic repair when the failure classification is repairable
- writes a `prompt.json` payload per phase
- writes a `skills.json` activation snapshot per phase
- writes structured planner/reviewer request, response, and runtime artifacts
- writes `lineage-manifest.json` per phase
- records phase results in the ledger
- builds evaluation and ranking artifacts for the attempt
- compares outcomes against a baseline manifest and prior attempts
- writes a Markdown decision report plus machine-readable evaluation/ranking artifacts
- updates the idea’s `status.json`

Source:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/orchestration/engine.py`

### Architectural Character

This repo’s strongest idea is its emphasis on structure and traceability:

- ideas are materialized as folders, not just DB rows
- intake, planning, generation, validation, repair, and reporting are all saved as explicit artifacts
- attempts do not overwrite each other
- comparisons and ranking are centralized around persisted evaluation artifacts
- lineage and reproducibility are treated as first-class concerns

It treats orchestration state as a first-class artifact.

That makes it useful for:

- reproducible experiment ideation
- debugging orchestration behavior
- auditing which skills, prompts, planning decisions, and repair steps were active for a given run

### Skill Registry Model

The skill registry is unusually important in this repo. It encodes:

- reviewed versus unreviewed skills
- internal versus external sources
- pinned refs for external skills
- role-based routing
- phase-based activation
- forbidden skills
- registry doctoring and sync manifest generation

Source:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/skills/registry.py`

This is not just “load whatever skill exists.” It is a curated orchestration policy system.

Important implications:

- the repo optimizes for controlled autonomy
- skill usage is intended to be auditable
- marketplace-style dynamic installs are intentionally constrained

### Originality Handling

The originality review is heuristic and string-based.

It looks for:

- direct references to common architectures like GPT-2, LLaMA, Mistral
- too-few novelty claims
- missing forbidden fallback patterns
- violation of the 2.1B parameter cap
- vague use of “generic” patterns without explicit rejection

Source:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/idea_spec/originality.py`

This is useful as a lightweight gate, but it is not retrieval-backed novelty checking. Another agent should not mistake it for a true originality verifier.

### Training and Execution Reality

The repo is no longer just “generate a few stubs and dynamically import them.” The current execution model is:

- structured intake and `DesignIR` compilation
- deterministic generated `package/` output
- top-level `train.py` / `eval.py` compatibility entrypoints
- shared runtime-owned phase semantics
- preflight validation before phase spend
- bounded deterministic repair for certain failure classes

That is materially stronger than a pure orchestration shell.

The remaining limit is also important: the runtime is still intentionally narrow and somewhat synthetic compared with a production training stack. It proves disciplined experiment packaging, validation, and orchestration more than large-scale modeling sophistication.

### Testing Signal

Most useful integration tests:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/tests/test_lifecycle.py`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/tests/test_orchestration.py`

What those tests confirm:

- submit creates the expected handoff, `DesignIR`, generated package, and config structure
- free-text and structured bundle intake both work
- full and partial attempts are tracked separately
- preflight, repair, lineage, and structured agent artifacts are persisted
- evaluation and ranking artifacts are written
- attempt numbering is stable and non-overwriting

The broader test surface now also covers:

- handoff normalization
- `DesignIR` compilation and validation
- generation layout and plugin contracts
- runtime phase semantics
- preflight validation
- repair classification and retries
- evaluation aggregation
- baseline and ranking behavior
- resource planning
- dataset planning
- lineage manifests

This is a good sign. The repo’s tests align closely with its core value proposition.

### Strengths

- Structured intake from either free text or researcher bundles
- Explicit internal design representation via `DesignIR`
- Deterministic multi-file package generation
- Clear lifecycle semantics
- Strong artifact traceability
- Preflight validation and bounded repair
- Resource planning, dataset planning, evaluation, ranking, and lineage are integrated into the run loop
- Good separation between intake, planning, generation, orchestration, evaluation, and tracking
- Skill governance is treated seriously
- Tests validate the main workflow

### Weaknesses and Risks

- Runtime semantics remain intentionally narrow and somewhat synthetic
- Originality review is shallow
- Repair is deterministic and rule-based rather than open-endedly intelligent
- Ranking is same-idea focused rather than a broader cross-idea research portfolio
- This is still not a production-grade full ML training platform

### Best Starting Files for Another Agent

Read in this order:

1. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/README.md`
2. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/cli.py`
3. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/orchestration/engine.py`
4. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/planning/admission.py`
5. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/src/auto_llm_innovator/validation/preflight.py`
6. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator/tests/test_lifecycle.py`

---

## Repo 2: auto-llm-researcher

Remote:

- `https://github.com/joelhenwang/llm-ideas-researcher`

Purpose from repo behavior:

- continuously discover research sources
- convert them into deduped research items
- score them for a very specific target regime
- synthesize evidence-aware experiment briefs and mixed-study variants
- persist source/run/candidate/lifecycle state in SQLite
- support candidate review, approval, and downstream handoff
- expose runtime health and daemon heartbeat state for unattended operation

This repo now feels like the upstream research-program manager for the workspace rather than only an idea-mining script.

### Core Entry Points

CLI:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/cli.py`

Main research pipeline:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/orchestration/pipeline.py`

OpenCode synthesis:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/orchestration/opencode.py`

Scoring:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/analysis/scoring.py`

Storage:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/storage.py`

Mixing candidate studies:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/orchestration/mix.py`

Daemon and runtime health:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/orchestration/daemon.py`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/environment.py`

### Pipeline Behavior

The main method is `ResearchPipeline.run_once(...)`.

The pipeline:

- creates a run record
- fetches arXiv results for configured topics
- consumes pending manual URLs from the database
- optionally web-enriches collected sources
- persists raw sources
- merges sources into research items
- scores those items
- shortlists candidate items
- synthesizes experiment briefs
- writes Markdown briefs
- persists candidate payloads, lifecycle registration, and structured run stats
- marks successfully consumed manual sources as used

Source:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/orchestration/pipeline.py`

This remains a compact, coherent loop, but it is no longer just a brief writer. The pipeline now feeds directly into a candidate lifecycle ledger and a richer observability surface.

### Constraint Model

This repo is strongly opinionated about target constraints:

- GPT-2 tokenizer policy
- maximum model size of 2.1B parameters
- focus on text-only LLM experimentation
- rejection or down-ranking of work dependent on tokenizer redesign

That focus shows up not just in docs, but directly in the scoring heuristics and prompt templates.

### Scoring Logic

Scoring is now staged and more structured than the original one-pass keyword heuristic, but it is still primarily lexical and heuristic rather than embedding-based or retrieval-based.

It rewards:

- topic fit
- LLM fit and compatibility
- novelty and feasibility hints
- provenance and evidence signals
- auditable score breakdowns

It penalizes:

- tokenizer dependence
- multimodal or non-LLM drift
- scope mismatch and risk signals

It also attaches human-readable compatibility notes, inferred risks, and additive score components.

Source:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/analysis/scoring.py`

This is pragmatic, readable, and now better decomposed than before. It is still brittle enough that another agent should treat the scores as ranking hints rather than reliable semantic judgments.

### OpenCode Integration

The OpenCode synthesizer in this repo is more serious than the one in `auto-llm-innovator`.

It includes:

- availability checks
- an explicit cross-process file lock
- structured staged prompts
- JSON-only output requirements
- parsing of `opencode run --format json`
- export polling until assistant text becomes available
- deterministic fallback behavior

Source:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/orchestration/opencode.py`

The lock is especially important. The repo’s README explicitly notes serializing OpenCode usage to avoid concurrent provider issues.

Implication:

- this repo is designed for unattended operation
- it anticipates runtime instability and contention
- it prefers robustness over maximum throughput

### Storage Model

The SQLite store persists:

- manual sources
- runs
- raw sources
- research items
- experiment candidates
- mixed candidates
- candidate registry state
- candidate lifecycle events

Source:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/storage.py`

This is a strong design choice because it gives the repo:

- resumability
- auditability
- rebuild support for old candidates
- an explicit review surface
- an easy bridge to downstream tooling

### Study Mixing

The `mix_studies` workflow tries to combine previously generated candidates into fusion ideas.

It:

- selects recent or specified candidates
- scores pair/triple combinations
- rewards complementary mechanism categories
- penalizes title overlap and out-of-domain combinations
- synthesizes mixed experiment briefs

Source:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/orchestration/mix.py`

This is an interesting design choice because it elevates the repo from “summarize papers” to “compose new experiment directions from related studies.”

### Lifecycle and Handoff Layer

The repo now has a real candidate-management surface on top of synthesis output.

It includes:

- shared lifecycle registration for single-study and mix artifacts
- append-only candidate event history
- explicit review transitions such as approve, reject, defer, and reopen
- raw persisted payload export to `outputs/handoffs/` for downstream consumption
- CLI commands for listing, inspecting, reviewing, and exporting candidates

Source:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/storage.py`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/cli.py`

This matters because the repo is no longer only a generator of one-off Markdown briefs. It now manages a research backlog with explicit state and a concrete handoff boundary into `auto-llm-innovator`.

### Observability and Daemon Health

The repo also now has a meaningful unattended-operation surface.

It includes:

- structured per-run stats grouped into timings, source activity, ranking outcomes, candidate output counts, and failure counters
- decoded run summaries from storage rather than repeated ad hoc JSON decoding
- a `health` command that combines runtime summary, daemon heartbeat, and lock-file state
- a file-backed daemon heartbeat at `outputs/state/daemon-status.json`

Source:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/orchestration/daemon.py`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/storage.py`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/cli.py`

Implication:

- this repo is now designed not just to run unattended, but also to be inspected after the fact without opening SQLite manually

### Testing Signal

Most useful tests:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/tests/test_pipeline.py`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/tests/test_storage.py`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/tests/test_cli.py`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/tests/test_daemon.py`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/tests/test_opencode_lock.py`

What the tests suggest:

- the pipeline handles both success and partial failure cleanly
- manual sources remain pending on fetch failure
- lock behavior is intentionally tested
- candidate lifecycle and handoff transitions are treated as first-class workflow behavior
- CLI runtime-health and daemon-heartbeat behavior are now explicitly tested

One important practical update:

- the earlier `PYTHONPATH=src` packaging rough edge has been fixed in the repo state reflected here
- disabling machine-level pytest plugin autoload was still useful to get clean repo-local signal

### Strengths

- Clear end-to-end purpose
- Good persistence model
- Thoughtful OpenCode concurrency handling
- Useful constraint-aware ranking layer
- Candidate lifecycle and downstream handoff are now explicit
- Runtime health and daemon state are inspectable
- Tests reflect real control-flow concerns

### Weaknesses and Risks

- Ranking is heuristic and lexical
- Brief quality depends heavily on prompt discipline
- Review surfaces are still JSON-heavy and backlog UX is still early
- Observability is local-first and intentionally lightweight rather than a full telemetry stack
- Web enrichment and source quality can vary widely

### Best Starting Files for Another Agent

Read in this order:

1. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/README.md`
2. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/cli.py`
3. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/orchestration/pipeline.py`
4. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/analysis/scoring.py`
5. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/orchestration/opencode.py`
6. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/storage.py`
7. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/src/auto_llm_researcher/orchestration/daemon.py`
8. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher/tests/test_pipeline.py`

---

## Repo 3: deer-flow

Remote:

- `https://github.com/bytedance/deer-flow`

Purpose from repo behavior:

- provide a full general-purpose AI agent harness
- support subagents, sandboxing, long-term memory, skills, MCP, model routing, and multiple interfaces
- expose a gateway API and a browser UI
- support production-ish operation, not just local scripts

This repo is much larger than the other two and should be treated as a platform, not a single-purpose app.

### Layout Notes

The backend has two Python roots:

- `backend/app/` for gateway and IM-channel service code
- `backend/packages/harness/deerflow/` for the actual DeerFlow runtime package

This is important because a quick scan of `backend/` can be misleading if you only expect a `src/` package.

The LangGraph entrypoint confirms the real runtime package:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/langgraph.json`

### Main Runtime Entry Point

Lead-agent assembly:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/agents/lead_agent/agent.py`

This file is the single best place to understand DeerFlow’s core runtime.

It handles:

- runtime model resolution
- plan mode
- thinking mode
- reasoning effort
- bootstrap mode
- custom agent config
- tool loading
- middleware composition
- subagent enablement

### Middleware-Centric Architecture

The lead agent is composed around middleware rather than embedding all behavior directly into agent logic.

The middleware chain includes concerns like:

- thread data setup
- sandbox lifecycle
- summarization
- todo-list management
- token usage
- title generation
- memory updates
- image injection
- deferred tool filtering
- subagent limits
- loop detection
- clarification interception

Source:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/agents/lead_agent/agent.py`

This is a major design signal:

- DeerFlow is runtime-first
- cross-cutting concerns are modularized
- the platform is designed for long-lived, tool-heavy agent sessions

### Sandbox Architecture

The sandbox system is one of the strongest parts of the repo.

Local provider:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/sandbox/local/local_sandbox_provider.py`

AIO provider:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/community/aio_sandbox/aio_sandbox_provider.py`

The AIO provider supports:

- local container mode
- remote provisioner mode
- per-thread deterministic sandbox IDs
- thread-specific mounts for workspace/uploads/outputs
- skills directory mounting
- idle timeout cleanup
- warm pool reuse
- signal-based shutdown handling

This is much more than “run a command in Docker.” It is a fairly serious sandbox lifecycle manager.

### Subagent System

Subagents are another major subsystem.

Primary file:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/subagents/executor.py`

Capabilities visible from the executor:

- background task execution
- thread pool orchestration
- tool filtering by subagent config
- parent-model inheritance
- sandbox and thread-data passthrough
- streamed async execution
- accumulation of AI messages during streaming
- status tracking for pending/running/completed/failed/timed out

This makes DeerFlow materially more capable than the smaller repos in terms of agent architecture.

### Memory System

The memory middleware is a useful example of DeerFlow’s operational maturity.

Source:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/agents/middlewares/memory_middleware.py`

Notable behavior:

- it filters out tool chatter
- it filters out AI messages with tool calls
- it strips upload bookkeeping blocks from user messages
- it only queues meaningful user/assistant exchanges for memory extraction

This is exactly the kind of detail that matters in a production-ish agent harness.

### Skills System

Skill loading:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/skills/loader.py`

Observed design:

- skills live outside the backend package at the repo root
- both `public` and `custom` trees are scanned
- nested `SKILL.md` files are supported
- skill enablement is refreshed from extension state on disk rather than a stale in-process cache

This is a strong sign that the skills system is meant to be user-facing and mutable at runtime.

### Gateway API

Gateway entrypoint:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/app/gateway/app.py`

The gateway exposes REST endpoints for:

- models
- MCP config
- memory
- skills
- artifacts
- uploads
- threads
- agents
- suggestions
- channels

The important architectural note is that the gateway and the LangGraph agent runtime are separate processes. The gateway is not “the app” by itself; it is the management and support plane around the agent server.

### Frontend

The frontend is a fairly large Next.js app.

Useful starting points:

- workspace redirect entry: `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/frontend/src/app/workspace/page.tsx`
- workspace shell: `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/frontend/src/components/workspace/workspace-container.tsx`

Observed behavior:

- there is a static-demo mode that redirects to demo threads if configured
- there is a fully developed workspace UI for chats, agents, artifacts, settings, and more

The frontend codebase is much larger than the backend gateway layer alone would suggest. Another agent looking for UI behavior should expect a serious component tree, not a thin demo.

### Testing Signal

The repo has a large backend test suite under:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/tests`

That is a strong maturity indicator by itself. The range of test names suggests active attention to:

- model config and factory behavior
- MCP config and OAuth
- thread data and uploads
- sandbox tool security
- skills parsing and installation
- title generation
- subagent execution
- memory prompt injection
- gateway routers

The workspace now also has a Virtual Lab-specific validation surface that sits above raw backend tests:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/scripts/validate_virtual_lab.py`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/scripts/bootstrap_virtual_lab_env.py`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/VALIDATION_MATRIX.md`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/.github/workflows/virtual-lab-validation.yml`

That matters because Deer Flow is no longer only "a large repo with many tests." In this workspace it now acts as the control-plane owner for cross-repo validation as well:

- `fast` is the developer inner loop
- `acceptance` is the cross-repo vertical-slice gate
- `all` is the full release-style validation gate

Local execution in this shell is still blocked for Deer Flow specifically, but the blocker is narrower and better understood now:

- `auto-llm-researcher` and `auto-llm-innovator` validation runs pass from the workspace runner
- Deer Flow validation remains `blocked by environment` until `uv` is installed and the backend is synced into a `pydantic` v2-capable environment

### Strengths

- Deepest engineering maturity in the workspace
- Strong sandbox and subagent architecture
- Middleware-based runtime design scales well
- Clear separation of harness, gateway, and UI
- Skills and memory are operationalized, not just conceptual
- Deer Flow now anchors the workspace-level validation and release-gate surface for the virtual lab

### Weaknesses and Risks

- Large surface area increases onboarding cost
- Logic is spread across multiple package roots and runtime layers
- Harder to reason about quickly than the smaller repos
- Local analysis without installed deps can only go so far

### Best Starting Files for Another Agent

Read in this order:

1. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/README.md`
2. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/README.md`
3. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/langgraph.json`
4. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/agents/lead_agent/agent.py`
5. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/community/aio_sandbox/aio_sandbox_provider.py`
6. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/subagents/executor.py`
7. `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/app/gateway/app.py`

---

## Comparative Analysis

### What Each Repo Optimizes For

`auto-llm-innovator` optimizes for:

- experiment structure
- originality gating
- phase tracking
- prompt and skill traceability

`auto-llm-researcher` optimizes for:

- idea discovery
- ranking under practical constraints
- persistent candidate generation
- candidate review and handoff
- unattended pipeline robustness

`deer-flow` optimizes for:

- general agent runtime capability
- operational tooling
- extensibility
- multi-interface deployment

### Relative Maturity

If another agent needs to estimate maturity quickly:

- most mature platform engineering: `deer-flow`
- most coherent focused application logic: `auto-llm-researcher`
- best experiment artifact discipline: `auto-llm-innovator`

### Likely Relationship Between the Repos

The likely conceptual chain is:

- `auto-llm-researcher` identifies, synthesizes, and curates promising ideas from papers and URLs
- `auto-llm-innovator` converts a chosen idea into a runnable experiment package
- `deer-flow` could serve as the broader orchestration environment, especially if research, innovation, and execution workflows are later exposed as skills or agents

This is an inference from code structure and project shape, not an explicit statement in the repos.

---

## Recommended Study Path for Another Agent

If the goal is to understand the whole workspace efficiently:

1. Read this file first.
2. Study `auto-llm-researcher` to understand the upstream idea-mining logic.
3. Study `auto-llm-innovator` to understand how an accepted idea becomes a tracked experiment bundle.
4. Study `deer-flow` last, focusing on runtime architecture rather than trying to read every file.

If the goal is to extend the small-model experimentation workflow:

1. Start with `auto-llm-researcher/orchestration/pipeline.py`
2. Then `auto-llm-innovator/orchestration/engine.py`
3. Then inspect whether DeerFlow skills or subagents could host similar behavior

If the goal is to extend platform/runtime capabilities:

1. Start with `deer-flow/backend/packages/harness/deerflow/agents/lead_agent/agent.py`
2. Then sandbox and subagent modules
3. Then gateway and frontend integration points

---

## Practical Notes From Local Verification

Commands that were useful during analysis:

- locating repos and manifests
- reading top-level READMEs and manifests
- tracing execution through CLI and orchestration modules
- sampling key backend/frontend paths in `deer-flow`
- running available tests

Test outcomes:

- `auto-llm-innovator`: passed under `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest -q`
- `auto-llm-researcher`: focused suites passed under `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest`
- `deer-flow`: the workspace runner now reports Deer Flow as `blocked by environment` with explicit remediation when `uv` is missing or the backend is not running under a `pydantic` v2-capable `uv` environment

One environment issue encountered:

- machine-level pytest plugin autoload caused unrelated failures at first
- disabling plugin autoload was necessary to get repo-local signal cleanly

Current validation entrypoints worth knowing:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/scripts/bootstrap_virtual_lab_env.py --sync-deerflow`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/scripts/validate_virtual_lab.py --layer fast`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/scripts/validate_virtual_lab.py --layer acceptance`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/scripts/validate_virtual_lab.py --layer all --format json`

---

## Final Assessment

This workspace contains:

- one focused upstream research-discovery pipeline
- one focused downstream experiment-materialization scaffold
- one large, production-leaning agent platform

The two smaller repos are easy to reason about and good for targeted extension. `deer-flow` is the strategically important repo if the project direction is toward a durable, interactive, multi-agent system.

If another agent is joining this workspace cold, the most useful mental model is:

- `auto-llm-researcher` finds, reviews, and hands off ideas
- `auto-llm-innovator` packages ideas into experiment workflows
- `deer-flow` is the advanced runtime substrate capable of hosting much richer versions of both
