# Workspace Autonomy TODO

This roadmap turns the architecture in [`ORCHESTRATION.md`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/ORCHESTRATION.md) and the implementation guide in [`PLAN.md`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/PLAN.md) into a concrete workspace backlog.

The target is no longer a bounded manual-smoke integration slice. The target is a dependable, fully autonomous virtual LLM lab where Deer Flow operates as the persistent lab operator across:

- [`auto-llm-researcher`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-researcher)
- [`auto-llm-innovator`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/auto-llm-innovator)
- [`deer-flow`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow)

The lab should remain CLI-first and repo-native. Deer Flow orchestrates the loop, but it does not replace researcher SQLite or innovator run ledgers as the durable source of truth.

## Current State

The workspace already has real autonomy foundations in place:

- researcher already supports discovery, candidate lifecycle review, handoff export, health, and daemon heartbeat
- innovator already supports structured bundle intake, `DesignIR`, staged phase execution, repair, comparison, and reporting
- Deer Flow already has a `lab` config boundary, `lab_*` tools, a virtual-lab skill, normalized result contracts, workflow state, staged report helpers, and a bounded autonomous loop

The workspace is therefore past the concept stage. It already has:

- a preserved cross-repo handoff contract
- Deer Flow-native orchestration primitives
- machine-readable workflow results
- acceptance-oriented validation scaffolding

What is not complete yet is the full-autonomy operating model:

- agents still rely on stricter-than-needed gating for candidate approval and phase promotion
- Deer Flow still needs a small orchestration ledger for resume-safe recovery
- scheduler, daemon, heartbeat, and recovery behavior are not yet the default operator path
- operator-facing summaries and status surfaces still need to be optimized for agents, not just humans
- environment bring-up for Deer Flow remains a practical blocker until `uv` bootstrap is boring and reliable

## Definition Of Complete

The workspace should be considered autonomy-complete when one daemon-triggered or scheduled Deer Flow pass can:

1. Refresh or inspect upstream research.
2. Select and review a candidate without human approval being required.
3. Export a preserved researcher handoff.
4. Create or reuse the linked innovator idea safely.
5. Run `smoke`, then continue to `small` and `full` when no obvious hard blocker exists.
6. Compare outcomes, stage a report, and record the next intended action.
7. Resume safely on the next pass without duplicating submission or corrupting repo-owned state.

The only hard gates that should remain in tool code are the obvious ones:

- missing or invalid state
- unsupported phase requests
- originality failure
- active duplicate run
- concurrency ceiling
- attempt ceiling
- retry ceiling
- resource admission failure

Candidate quality, ranking interpretation, and promotion judgment should otherwise be left to agents using structured evidence.

## Ordered Workstreams

## 1. Environment And Bootstrap Parity

Status: partially implemented, still blocked locally by Deer Flow environment setup.

What to finish:

- make `python3 scripts/bootstrap_virtual_lab_env.py` the one canonical readiness entrypoint
- ensure it can install or verify `uv`, sync Deer Flow backend, and confirm researcher and innovator import health
- make the fast validation layer reliable on a fresh machine without ad hoc shell steps

Why it matters:

- dependable autonomy starts with dependable bring-up
- if Deer Flow cannot be validated on demand, the workspace is not operationally autonomous even if the code path exists

Exit criteria:

- `uv` readiness is surfaced clearly
- Deer Flow backend sync is part of the documented bootstrap path
- `python3 scripts/validate_virtual_lab.py --layer fast --format json` is the normal first operator check

## 2. Autonomous Candidate Review In Deer Flow

Status: partially implemented through queue inspection, candidate inspection, review commands, and bounded autonomous selection of already approved candidates.

What to build:

- expand the Deer Flow autonomous loop so it may review and approve or reject candidates itself instead of requiring pre-approved candidates
- surface structured candidate review evidence to Deer Flow in compact agent-friendly summaries
- keep researcher as the durable owner of candidate lifecycle while Deer Flow becomes the normal operator of that lifecycle

Why it matters:

- full autonomy is blocked if approval still depends on a human
- agents need compact evidence summaries, not only full persisted payloads

Exit criteria:

- Deer Flow can inspect candidate evidence, make a review decision, and persist that decision through the existing researcher lifecycle boundary
- the autonomous loop can progress from discovery to handoff without manual approval

## 3. Light-Gate Promotion Policy

Status: partially implemented, but current policy remains stricter than the desired end state.

What to change:

- keep hard blocks for state integrity and budget integrity only
- remove default hard blocks for:
  - candidate preapproval
  - clean-pass-only promotion
  - warning-only outcomes
  - repair-recovered passes
  - resource downscale
  - best-so-far ranking
- continue to expose those signals in normalized tool output so agents can still decide conservatively

Why it matters:

- the current lab is guarded more like a supervised vertical slice than a fully autonomous operator
- the target system should trust agents with assessment while still preventing obvious corruption or runaway execution

Exit criteria:

- Deer Flow policy defaults match the light-gate autonomy model
- policy signals remain visible, but only obvious blockers stop execution automatically

## 4. Cross-Repo Orchestration Ledger And Resume State

Status: not yet complete.

What to build:

- add a small Deer Flow-owned orchestration ledger for recovery and linkage only
- record:
  - candidate -> handoff -> idea linkage
  - current loop status
  - last completed phase
  - next intended action
  - latest staged report paths
  - blocked reason when applicable

Why it matters:

- repo-native persistence already exists, but Deer Flow still needs a compact recovery index to resume intelligently
- this should not replace researcher or innovator ledgers; it should only make orchestration continuity durable

Exit criteria:

- interrupted autonomous runs can resume from the last known safe point
- duplicate submission and ambiguous link handling are both recoverable and explainable

## 5. Daemon, Scheduler, Heartbeat, And Recovery

Status: partially implemented in pieces, not yet unified as the default operating mode.

What to build:

- make Deer Flow the persistent lab operator through:
  - daemonized loop execution
  - recurring scheduled triggers
  - heartbeat artifacts
  - blocked-state reporting
  - stuck-run detection
  - retry-on-next-pass recovery

Why it matters:

- a lab is not fully autonomous if it only works when manually invoked from a thread
- scheduled and daemonized operation should be first-class, not an afterthought

Exit criteria:

- one scheduled or daemon-triggered pass can run the loop and leave a clear recovery target for the next pass
- operators can inspect heartbeat, last successful pass, and current blocked reason without reading raw logs

## 6. Operator Summaries And Agent-Facing Visibility

Status: partially implemented through staged reports and operations summaries, but still optimized more for manual inspection than autonomous decision-making.

What to build:

- expose compact structured summaries for:
  - candidate queue health
  - selected-candidate rationale
  - linked idea activity
  - latest phase outcomes
  - blocked items and likely next actions
- make those summaries the primary agent context instead of requiring raw artifact inspection for normal control flow

Why it matters:

- autonomy reliability depends heavily on what the agent can see quickly
- better summaries reduce duplicate work and brittle prompt reconstruction

Exit criteria:

- the autonomous loop can decide its next step from normalized summaries in the common case
- reports still link to underlying artifacts for auditability

## 7. Full-Loop Acceptance And Idempotency

Status: partially implemented through the current validation runner, but the acceptance story should now target complete autonomy rather than only manual-smoke success.

What to validate:

- autonomous happy path across selection, review, handoff, submit, phase progression, and final report staging
- idempotent reruns that reuse linked ideas safely
- clean blocking on active duplicate runs or missing linked state
- recovery after interruption
- environment readiness from one canonical bootstrap flow

Why it matters:

- autonomy should be measured by reliable continuation, not only by first-run success

Exit criteria:

- the acceptance layer proves the lab can run, stop, and resume safely as an autonomous system

## Sequencing

Implementation should proceed in this order:

1. environment/bootstrap parity
2. autonomous candidate review in Deer Flow
3. light-gate promotion policy
4. orchestration ledger and resume state
5. daemon/scheduler + heartbeat
6. operator summaries and recovery loop
7. full-loop acceptance and idempotency hardening

That order keeps the current handoff contract intact, expands autonomy authority deliberately, and turns Deer Flow into the persistent operator without inventing a new cross-repo persistence model.
