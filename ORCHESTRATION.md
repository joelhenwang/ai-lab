# Orchestration Guide

## Purpose

This workspace contains three complementary systems:

1. `auto-llm-researcher`
2. `auto-llm-innovator`
3. `deer-flow`

The target operating model is a fully autonomous virtual LLM lab where Deer Flow acts as the persistent lab operator across the other two repos.

The lab should be able to:

- discover promising LLM research directions autonomously
- review and rank candidate ideas
- export structured handoffs without manual copy-paste
- run staged experiment attempts across `smoke`, `small`, and `full`
- compare results, decide next actions, and continue work on later passes
- operate through both daemonized and scheduled execution

## Role Of Each Repository

### `auto-llm-researcher`

Responsible for upstream discovery and review substrate.

Core responsibilities:

- ingest arXiv and manual sources
- enrich and score research items
- synthesize single-study and mixed-study candidates
- persist lifecycle review state in SQLite
- export handoff payloads for downstream systems
- expose health and daemon heartbeat surfaces

### `auto-llm-innovator`

Responsible for downstream experiment planning and execution.

Core responsibilities:

- accept preserved researcher handoff bundles
- compile ideas into `DesignIR`
- generate runnable experiment packages
- run staged attempts (`smoke`, `small`, `full`)
- persist evaluation, ranking, comparison, and report artifacts
- expose enough machine-readable status for Deer Flow to resume safely

### `deer-flow`

Responsible for persistent orchestration and operator-facing state.

Core responsibilities:

- coordinate the end-to-end loop
- manage daemonized and scheduled lab passes
- maintain orchestration memory and recovery state
- expose `lab_*` tools and the virtual-lab skill
- stage user-facing reports and operator summaries

## Recommended Operating Model

## Persistent Operator Pattern

Use Deer Flow as the top-level persistent operator.

Do not merge the internal runtime logic of researcher or innovator into Deer Flow. Instead:

- keep researcher and innovator as separate systems with their own persistence
- preserve the existing handoff contract between them
- let Deer Flow call them through the `lab` tooling layer
- let Deer Flow own orchestration continuity, loop scheduling, and staged reports

This keeps the workspace modular while still giving the lab one normal operator path.

## Why Full Autonomy Is Feasible

The workspace already has the critical foundations:

1. researcher exports handoff JSON under `outputs/handoffs/`
2. innovator already accepts `submit --bundle-file`
3. Deer Flow already has `lab` config, `lab_*` tools, a virtual-lab skill, normalized contracts, and a bounded autonomous loop
4. each repo already owns durable state in a way Deer Flow can reference instead of replacing

The remaining work is therefore not to invent a new architecture. It is to expand authority, resumability, scheduling, and visibility around the architecture that already exists.

## Source Of Truth Rule

Each system keeps ownership of its own durable state.

### `auto-llm-researcher` owns

- `outputs/researcher.db`
- `outputs/briefs/`
- `outputs/mixes/`
- `outputs/handoffs/`
- candidate lifecycle review state

### `auto-llm-innovator` owns

- `ideas/<idea_id>/`
- phase attempts and run artifacts
- `design_ir.json`
- generated packages
- evaluation, ranking, and decision reports

### `deer-flow` owns

- thread-level conversation state
- orchestration decisions
- staged reports copied into Deer Flow outputs
- small recovery-oriented orchestration metadata such as:
  - candidate -> handoff -> idea linkage
  - current loop status
  - latest staged report paths
  - next intended action

Deer Flow should not become the canonical storage layer for researcher or innovator state.

## Workspace Strategy

Deer Flow's stock sandbox model is still thread-local. Because of that, the lab should continue to rely on a shared host workspace boundary plus custom `lab` tools.

For this workspace, the integration root remains:

- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator`
- `/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow`

The `lab` config section should continue to resolve these repo roots explicitly. Deer Flow thread outputs remain presentation artifacts only.

## Interoperability Contract

## Preserved Cross-Repo Handoff

Researcher output:

- `auto-llm-researcher/outputs/handoffs/<artifact_id>.json`

Innovator input:

- `innovator submit --bundle-file /path/to/handoff.json`

Decision:

- do not invent a new cross-repo bundle format
- keep researcher handoff JSON as the only structured handoff boundary used by innovator

## Deer Flow Tooling Layer

Deer Flow should remain the normal orchestration surface through the `lab` tool group.

The tooling layer should continue to expose researcher-side, innovator-side, and summary/report tools, while moving the default operating path toward autonomous loop execution rather than manual smoke-only orchestration.

Every tool should keep returning normalized machine-readable output with:

- operation
- source repo
- status
- entity id
- summary
- artifact paths
- workflow state
- next actions
- policy signals
- compact `data` summaries

## Full Autonomous Loop

The target Deer Flow workflow is:

1. Refresh or inspect upstream research.
2. Inspect the candidate queue.
3. Review candidate evidence and choose a candidate or mix.
4. Record an autonomous approve, reject, or defer decision.
5. Export handoff JSON.
6. Create or reuse the linked innovator idea.
7. Launch `smoke`.
8. Continue to `small` and `full` unless an obvious hard blocker exists.
9. Compare outcomes and interpret next action.
10. Stage a report plus compact operator summaries.
11. Schedule the next pass or leave a recovery target for the daemon.

## Expected Orchestration State

Deer Flow should maintain lightweight orchestration state for its own control loop, such as:

- `research_pending`
- `candidate_selected`
- `handoff_exported`
- `innovator_submitted`
- `smoke_running`
- `small_running`
- `full_running`
- `blocked`
- `completed`

This state helps Deer Flow resume and summarize work. It does not replace repo-native ledgers.

## Light Hard Gates

Full autonomy does not mean unbounded autonomy. The tool layer should keep only the obvious hard gates:

- missing or invalid state
- unsupported phase
- originality failure
- active duplicate run
- concurrency ceiling
- attempt ceiling
- retry ceiling
- resource admission failure

These must stay machine-enforced in tool code.

The following should no longer be hard-blocked by default:

- candidate preapproval
- clean-pass-only promotion
- warning-only outcomes
- repair-recovered outcomes
- resource downscale
- best-so-far ranking requirements

Those signals should still be surfaced so agents can make informed decisions.

## Scheduler And Daemon Model

The end state is both daemonized and scheduled:

- Deer Flow can run a persistent lab loop
- recurring scheduled triggers can wake the lab and create fresh operator work
- each pass writes heartbeat and status artifacts
- the next pass can resume from the last linked candidate or idea when appropriate

That combination is the intended production shape for the virtual lab.
