# Full-Autonomy Implementation Guide

## Goal

Turn this workspace into a daemonized and scheduled Deer Flow-operated virtual LLM lab that can autonomously:

- discover and inspect research
- select, review, and hand off candidates
- create or reuse innovator ideas
- run, compare, and continue staged experiments
- stage reports and carry forward the next intended action on later passes

The lab remains CLI-first and repo-native. Deer Flow orchestrates the loop, but it does not replace researcher or innovator persistence.

## Why

Full autonomy is now feasible because the workspace already has the essential boundaries in place:

- researcher already exports preserved handoff JSON under `outputs/handoffs/`
- innovator already accepts those bundles through `submit --bundle-file`
- Deer Flow already has `lab` config, `lab_*` tools, normalized result contracts, workflow state, a virtual-lab skill, and a bounded autonomous loop
- all three repos already persist durable artifacts and run state in ways Deer Flow can reference instead of reinventing

The remaining work is mostly operational:

- expand autonomy authority from pre-approved/manual flow to agent-owned flow
- simplify policy defaults down to obvious hard blockers
- add resume-safe orchestration state
- make daemon, scheduler, heartbeat, and operator summaries first-class

## Target Architecture

Deer Flow is the persistent operator.

`auto-llm-researcher` remains the upstream discovery and review substrate.

`auto-llm-innovator` remains the downstream experiment engine.

The preserved cross-repo handoff stays unchanged:

- researcher handoff JSON is the only structured bundle format used by innovator

Deer Flow owns orchestration continuity only:

- candidate -> handoff -> idea linkage
- current loop status
- latest staged report paths
- last completed phase
- next intended action
- blocked reason and resume target

That orchestration metadata must stay small and recovery-oriented. It does not replace researcher SQLite or innovator idea/run ledgers.

## Implementation Roadmap

### 1. Environment And Bootstrap Parity

- Make `python3 scripts/bootstrap_virtual_lab_env.py` the one canonical readiness entrypoint.
- Ensure it can install or verify `uv`, sync Deer Flow backend, and confirm repo import health.
- Treat `python3 scripts/validate_virtual_lab.py --layer fast --format json` as the normal first operator check.

Current status after implementation:

1. The canonical operator flow is now:
   - `python3 scripts/bootstrap_virtual_lab_env.py`
   - `python3 scripts/validate_virtual_lab.py --layer fast --format json`
2. [`scripts/bootstrap_virtual_lab_env.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/scripts/bootstrap_virtual_lab_env.py) now auto-installs or verifies `uv`, runs Deer Flow backend sync by default, emits grouped readiness output, and supports `--verify-only`.
3. [`scripts/virtual_lab_validation_common.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/scripts/virtual_lab_validation_common.py) is now the shared source of truth for:
   - `uv` discovery and user-path resolution
   - `uv` installation
   - Deer Flow backend sync readiness
   - Deer Flow backend environment probing
   - researcher and innovator import checks
4. [`scripts/validate_virtual_lab.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/scripts/validate_virtual_lab.py) now reuses that shared environment logic and no longer depends on the caller shell already knowing where `uv` lives.
5. Validation docs have been updated to reflect one canonical bootstrap path.

What this phase proved:

1. `python3 scripts/bootstrap_virtual_lab_env.py --verify-only --format json` now reports all readiness sections cleanly from the current workspace state.
2. `python3 scripts/bootstrap_virtual_lab_env.py` successfully installs `uv` when missing, syncs Deer Flow backend dependencies, and verifies `pydantic` v2 availability in the Deer Flow-managed environment.
3. After bootstrap, `python3 scripts/validate_virtual_lab.py --layer fast --format json` no longer reports Deer Flow as `blocked by environment`.

Residual follow-up from phase 1:

1. The environment bootstrap work is complete enough to treat `fast` as the normal safety rail for later autonomy phases.
2. Deer Flow backend test collection is no longer blocked by environment or docstring issues.
3. Subsequent phases should start from the now-green readiness and validation baseline rather than reopening bootstrap work.

### 2. Autonomous Candidate Review In Deer Flow

- Expand `lab_autonomous_loop` so it may inspect candidate evidence and call candidate review itself before handoff.
- Keep researcher as the durable owner of candidate lifecycle state.
- Add compact candidate evidence summaries so Deer Flow agents can decide from structured signals instead of only raw artifact inspection.

Current status after implementation:

1. `python3 scripts/validate_virtual_lab.py --layer fast --format json` is now green again, including Deer Flow backend `fast` with `68 passed`.
2. [`deer-flow/backend/packages/harness/deerflow/lab/tools.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/tools.py) now has valid Google-style tool docstrings, so LangChain tool parsing no longer blocks test collection.
3. [`deer-flow/backend/packages/harness/deerflow/lab/contracts.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/contracts.py) now defines `LabCandidateReviewSummary`, and normalized candidate results expose it as a top-level field.
4. `lab_candidate_show` and `lab_candidate_review` now return compact review summaries built from the researcher `show` payload, including mechanism summary, evidence highlights, uncertainties, rejection reasons, downstream linkage, and latest review note.
5. `lab_autonomous_loop` now scans the queue in order, skips already `handed_off`, `rejected`, or `deferred` candidates, deterministically reviews `pending_review` candidates, persists decisions through the existing researcher review tool, and only continues to handoff after an existing or newly persisted approval.
6. Autonomous reporting now includes a dedicated review section, and staged loop results surface the persisted review result when a mutation occurred.
7. Deer Flow backend tests now cover candidate and mix review-summary shaping, autonomous approve/reject/defer behavior, skip-and-continue queue scanning, and the updated acceptance path that includes autonomous review before handoff.

What this phase proved:

1. Deer Flow can now autonomously approve a `pending_review` candidate when a mechanism summary and evidence highlights are present.
2. Deer Flow rejects candidates with researcher-provided `rejection_reasons` and defers candidates with incomplete evidence without exporting a handoff.
3. Already approved candidates remain idempotent and do not trigger redundant review mutations.
4. Rejected or deferred candidates are surfaced with reasons and skipped during queue scanning rather than being silently overridden.
5. The preserved researcher handoff and innovator submission contract remains unchanged while Deer Flow gains review authority.

Residual follow-up from phase 2:

1. Promotion policy after innovator submit and smoke/small/full progression is still stricter than the target light-gate model.
2. Deer Flow still lacks the small orchestration ledger and recovery-oriented resume state planned for phase 4.
3. Daemon, scheduler, heartbeat, and compact recovery summary work remain untouched.

### 3. Light-Gate Promotion Policy

- Keep hard blocks for missing or invalid state, originality failure, unsupported phase, active duplicate run, concurrency ceiling, attempt ceiling, retry ceiling, and resource admission failure.
- Remove default hard blocks for candidate preapproval, clean-pass-only promotion, warning-only outcomes, repair-recovered outcomes, resource downscale, and best-so-far ranking.
- Keep those softer signals visible in normalized tool output so agents can still act conservatively.

Current status after implementation:

1. `python3 scripts/validate_virtual_lab.py --layer fast --format json` is green again, including Deer Flow backend `fast` with `70 passed`.
2. [`deer-flow/backend/packages/harness/deerflow/config/lab_config.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/config/lab_config.py) now defaults to light-gate promotion behavior instead of strict gating for candidate preapproval, clean-pass-only promotion, warning-only outcomes, repair recovery, resource downscale, and best-so-far ranking.
3. [`deer-flow/backend/packages/harness/deerflow/lab/policy.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/policy.py) now keeps hard denials only for unsupported or invalid state, non-promotable prerequisite evidence, originality failure, concurrency ceiling, attempt ceiling, retry ceiling, and resource admission failure.
4. The same policy evaluator now emits advisory `LabPolicySignal` entries for non-clean prior phase results, `warning_only_result`, `repair_recovery`, `resource_downscaled`, and `not_best_so_far` when those conditions are visible but no longer blocking by default.
5. [`deer-flow/backend/packages/harness/deerflow/lab/tools.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/tools.py) now preserves `policy_signals` on successful `lab_innovator_run` results in addition to blocked ones, while keeping `policy_evidence` attached in both cases.
6. Deer Flow backend tests now cover the relaxed success-path behavior for warning-only, repaired, downscaled, non-clean, and not-best-so-far promotion cases, plus autonomous-loop continuity past a warning-only smoke result with report staging still intact.

What this phase proved:

1. Deer Flow can now continue from `smoke` to `small` when the latest smoke evidence is warning-only, repaired, downscaled, or otherwise non-clean but still promotable.
2. Deer Flow can now continue from `small` to `full` when the latest small attempt is not best-so-far, while still surfacing that condition in normalized output.
3. Successful `lab_innovator_run` results now carry the same policy context agents need for conservative decision-making instead of only exposing that context on blocked runs.
4. Hard blockers for unsupported phase, missing prerequisite state, non-promotable evidence, originality failure, concurrency ceiling, attempt ceiling, retry ceiling, and resource admission failure remain enforced.
5. The bounded autonomous loop can now progress through a warning-only smoke case without reverting to manual gating, while still staging the normal Deer Flow report bundle.

Residual follow-up from phase 3:

1. Deer Flow still lacks the small orchestration ledger and recovery-oriented resume state planned for phase 4.
2. Loop history now records useful facts, but it is still retrospective and not yet the resumable linkage cache needed for safe continuation across passes.
3. Daemon, scheduler, heartbeat, and compact recovery-summary work remain untouched.

### 4. Cross-Repo Orchestration Ledger And Resume State

- Add a small Deer Flow-owned orchestration ledger for linkage and recovery only.
- Record candidate -> handoff -> idea linkage, current loop status, latest staged report paths, last completed phase, next intended action, and blocked reason.
- Make autonomous reruns reuse that state before creating new work.

Current status after implementation:

1. `python3 scripts/validate_virtual_lab.py --layer fast --format json` is green again, including Deer Flow backend `fast` with `75 passed`.
2. [`deer-flow/backend/packages/harness/deerflow/lab/contracts.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/contracts.py) now defines `LabOrchestrationState`, and [`deer-flow/backend/packages/harness/deerflow/lab/workflow.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/workflow.py) now includes `small_running` and `full_running` workflow statuses for resume-safe phase tracking.
3. [`deer-flow/backend/packages/harness/deerflow/lab/operations.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/operations.py) now owns `.deerflow-lab/orchestration-state.json` load, write, clear, and repo-reconciliation helpers alongside the existing loop-history helpers.
4. [`deer-flow/backend/packages/harness/deerflow/lab/tools.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/tools.py) now exposes a read-only `lab_orchestration_state` tool that returns the current ledger plus repo-confirmation facts about linked idea existence, handoff-path existence, running state, and whether Deer Flow repaired stale state during the read.
5. The same tool module now refactors `lab_autonomous_loop` into a resume-first control path:
   - explicit `candidate_id` still wins over ledger state
   - linked ideas from the ledger are resumed before queue scanning
   - preserved handoffs from the ledger can be resubmitted without re-export
   - stale or conflicting ledger state is repaired from repo-native researcher and innovator truth
   - the loop writes orchestration checkpoints after candidate selection, handoff export, submit or linked-idea reuse, each running phase boundary, each successful phase completion, and final report staging
6. Staged autonomous-loop results now include serialized `data.orchestration_state`, so later phases and operators can consume a compact recovery summary without reparsing reports or loop history.
7. Deer Flow backend tests now cover empty-state orchestration reads, ledger repair, linked-idea resume, stale-ledger fallback, running-link blocking with persisted blocked reason, and final ledger persistence of staged report and manifest paths.
8. The workspace virtual-lab skill and discoverability tests now include `lab_orchestration_state` as part of the supported operator visibility surface.

What this phase proved:

1. Deer Flow can now resume an already linked idea from persisted orchestration state without re-handoff or re-submit when repo-native innovator state confirms the linkage.
2. Deer Flow can now recover from stale ledger state by repairing or clearing it and falling back to fresh candidate selection without trusting stale cache entries over repo-native truth.
3. A blocked rerun against an already-running linked idea now persists a stable blocked reason and next intended action for later operator or daemon passes.
4. The orchestration ledger remains small and recovery-oriented rather than duplicating researcher SQLite or innovator attempt ledgers.
5. Final staged autonomous reports now carry both human-readable artifacts and machine-readable continuity state for the next pass.

Residual follow-up from phase 4:

1. Daemon, scheduler, heartbeat, and pass-level status artifacts are still not first-class.
2. The new orchestration ledger exists, but there is not yet one reusable daemon or scheduled pass wrapper that writes heartbeat and last-success metadata around `lab_autonomous_loop`.
3. Compact recovery summaries are partially present through `data.orchestration_state`, but Phase 6 still needs a dedicated summary artifact optimized for “what should I do now?” without reading the full staged report.

### 5. Daemon, Scheduler, And Heartbeat

- Make Deer Flow capable of running as both a persistent loop and a scheduled operator.
- Add heartbeat, last-success, blocked-reason, and resume-target artifacts.
- Detect stuck or already-running work and defer safely to the next pass when needed.

Current status after implementation:

1. `python3 scripts/validate_virtual_lab.py --layer fast --format json`, `--layer acceptance --format json`, and `--layer all --format json` are all green again. Deer Flow backend `fast` now reports `85 passed`, and cross-repo acceptance reports `7 passed`.
2. [`deer-flow/backend/packages/harness/deerflow/config/lab_config.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/config/lab_config.py) now defines `LabRuntimeConfig` with daemon interval, scheduler interval, and stale-runtime defaults.
3. [`deer-flow/backend/packages/harness/deerflow/lab/contracts.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/contracts.py) now defines `LabRuntimeStatus`, `LabRuntimeLock`, and `LabPassRecord`, while [`deer-flow/backend/packages/harness/deerflow/lab/operations.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/operations.py) now owns `.deerflow-lab/runtime-status.json`, `.deerflow-lab/runtime.lock.json`, `.deerflow-lab/pass-history.jsonl`, and pass-output directory helpers.
4. [`deer-flow/backend/packages/harness/deerflow/lab/runtime.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/runtime.py) now owns the shared `run_lab_pass(...)`, `run_lab_daemon(...)`, and `run_lab_scheduler(...)` runtime entrypoints, and [`deer-flow/backend/packages/harness/deerflow/lab/runtime_cli.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/runtime_cli.py) now exposes `pass`, `daemon`, `scheduler`, and `status`.
5. [`deer-flow/backend/packages/harness/deerflow/lab/tools.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/tools.py) now routes `lab_autonomous_loop` through the shared runtime pass runner and exposes a new read-only `lab_runtime_status` tool.
6. Tool-driven autonomous passes still stage Deer Flow virtual output paths, while non-thread runtime passes now stage host-side artifacts under `.deerflow-lab/passes/<pass_id>/`, and the orchestration ledger now records absolute host paths for those non-thread report and manifest artifacts.
7. Runtime lock behavior is now first-class:
   - fresh Deer Flow runtime locks block a second pass or loop process
   - stale locks are reclaimed only when repo-native linked work is idle
   - stale locks are not reclaimed when the linked innovator idea is still running
8. The virtual-lab config example, skill docs, validation runner, runtime-model tests, runtime-loop tests, and one runtime-path acceptance test were all updated to match the new surfaces.

What this phase proved:

1. Deer Flow now has one reusable pass runner shared by the lab tool wrapper and the standalone runtime CLI path.
2. Non-thread passes can now write heartbeat, lock, pass-history, and staged report artifacts without depending on Deer Flow thread outputs.
3. A stale Deer Flow runtime process no longer implies a duplicate restart; the runtime now checks repo-native running state before reclaiming control.
4. The scheduler and daemon loops can now keep sleeping-state heartbeat metadata while reusing the same bounded pass logic as one-shot execution.
5. Resume from persisted Phase 4 linkage now works through the new runtime path without duplicating innovator submit when the linked idea already exists.

Residual follow-up from phase 5:

1. Phase 6 still needs a dedicated compact operator-summary artifact; the runtime now stages reports, runtime heartbeat, and orchestration state, but not yet a single machine-readable “what should I do now?” summary file.
2. `lab_runtime_status` and `lab_orchestration_state` now expose complementary state, but the next pass still does not begin from one compact summary artifact before consulting ledger and repo-native truth.
3. Runtime pass history exists, but it is still pass-oriented rather than the concise operator-facing summary surface planned for normal autonomous context loading.

### 6. Operator Summaries And Recovery Loop

- Expose compact summaries for backlog state, linked idea activity, recent phase outcomes, blocked items, and likely next actions.
- Make those summaries the normal context used by autonomous operators.
- Ensure the next pass can resume or block cleanly without re-deriving the whole workspace state from scratch.

Current status after implementation:

1. `python3 scripts/validate_virtual_lab.py --layer fast --format json`, `--layer acceptance --format json`, and `--layer all --format json` are all green again. Deer Flow backend `fast` now reports `88 passed`, cross-repo acceptance reports `7 passed`, and the optional extended layer is also green.
2. [`deer-flow/backend/packages/harness/deerflow/lab/contracts.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/contracts.py) now defines `LabOperatorSummary`, and [`deer-flow/backend/packages/harness/deerflow/lab/operations.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/operations.py) now owns `.deerflow-lab/operator-summary.json` plus load, write, path, pass-history read, and summary-build helpers.
3. The compact operator summary is now machine-readable first and includes:
   - current linked candidate and idea
   - current orchestration workflow status
   - latest completed phase
   - latest blocked reason
   - next intended action
   - latest report and manifest paths
   - compact backlog summary
   - recent pass history capped to the newest three records
4. [`deer-flow/backend/packages/harness/deerflow/lab/runtime.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/runtime.py) now writes the operator summary on every runtime pass exit:
   - early blocked exit from runtime lock acquisition
   - exception or failure exit
   - normal success or blocked exit after pass-history append
5. The same runtime module now includes `operator_summary` in `load_runtime_status_summary()` and stages `operator-summary.json` into thread outputs for `lab_autonomous_loop` runs while keeping it out of `presentable_paths`.
6. The next autonomous pass now loads the operator summary before consulting orchestration state, treats summary candidate and idea hints as advisory only, ignores explicit-candidate conflicts, and falls back cleanly to the existing ledger-first path when the summary is missing, stale, or inconsistent.
7. [`deer-flow/backend/packages/harness/deerflow/lab/tools.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/deer-flow/backend/packages/harness/deerflow/lab/tools.py) now exposes a new read-only `lab_operator_summary` tool, and `lab_runtime_status` now also echoes the compact summary for parity with runtime CLI status output.
8. The Deer Flow config example, virtual-lab skill docs, model tests, runtime tests, tool tests, and skill discoverability tests were all updated to match the new summary surface.

What this phase proved:

1. Deer Flow now has one canonical machine-readable “what should I do now?” artifact under `.deerflow-lab/operator-summary.json` without reparsing the staged markdown policy report.
2. The next pass can begin from compact summary state plus repo-native confirmation rather than rebuilding the entire workspace picture from scratch.
3. Thread-backed autonomous runs now stage both the readable report bundle and the compact operator summary bundle without changing the default presented files.
4. Stale or conflicting summary state does not override explicit user input, reconciled orchestration ledger state, or repo-native researcher and innovator truth.
5. The Phase 6 operator-summary and recovery-context layer is now implemented on top of the existing Phase 4 and Phase 5 runtime and orchestration surfaces rather than as a parallel control path.

Residual follow-up from phase 6:

1. The current roadmap and acceptance criteria are now implemented and green under the existing validation layers.
2. Any future work should be treated as follow-on improvements beyond this roadmap rather than unfinished items from phases 1 through 6.

## Acceptance

Complete autonomy means one scheduled or daemon-triggered pass can:

1. discover or inspect candidate work
2. select and review a candidate
3. export the preserved handoff
4. create or reuse the linked innovator idea
5. advance through phases until an obvious hard stop condition appears
6. stage a report and operator summary
7. resume safely on the next pass without duplicating submission or corrupting repo-native state

## Important Interface And Behavior Changes

- Keep researcher handoff JSON as the only cross-repo bundle format used by innovator.
- Change Deer Flow policy defaults from strict promotion gating to light gating.
- Expand `lab_autonomous_loop` so it may autonomously call candidate review before handoff.
- Add a small Deer Flow orchestration ledger for recovery-only metadata under `.deerflow-lab/orchestration-state.json`.
- Add a read-only `lab_orchestration_state` tool for inspecting Deer Flow recovery state and repo-confirmed linkage.
- Extend Deer Flow workflow status with `small_running` and `full_running` for resume-safe phase tracking.
- Add Deer Flow runtime artifacts under `.deerflow-lab/` for heartbeat, lock, pass history, and host-side non-thread staged reports.
- Add `LabRuntimeConfig`, `LabRuntimeStatus`, `LabRuntimeLock`, and `LabPassRecord` as new Deer Flow runtime contracts.
- Add `python -m deerflow.lab.runtime_cli pass|daemon|scheduler|status` as the CLI-first runtime surface.
- Add a read-only `lab_runtime_status` tool for inspecting Deer Flow heartbeat, pass, and resume state.
- Add `LabOperatorSummary` plus `.deerflow-lab/operator-summary.json` as the compact Deer Flow recovery summary artifact.
- Add a read-only `lab_operator_summary` tool and include `operator_summary` in runtime status payloads and staged autonomous-loop artifacts.

## Test Plan

- autonomous happy path from candidate selection through final staged report
- idempotent rerun that reuses a linked idea instead of duplicating submission
- running-work protection when the linked idea is already active
- hard-blocker coverage for originality failure, resource admission failure, unsupported or missing state, and duplicate active run
- soft-outcome continuity where warning-only, repair-recovered, or downscaled runs remain visible but do not hard-stop by default
- runtime lock, heartbeat, and pass-history behavior for one-shot, daemon, and scheduler execution
- scheduler and daemon recovery where interrupted work resumes cleanly on the next pass
- environment readiness from one canonical bootstrap flow covering `uv`, Deer Flow sync, and repo import health

How the next agent should use this test plan:

1. Update or extend the existing Deer Flow backend tests first. Do not create a parallel validation story outside the current runner and test suites.
2. Keep `fast` focused on bootstrap, policy, and tooling behavior.
3. Keep `acceptance` focused on the full autonomous loop and resume behavior.
4. Only expand `all` when artifact staging or presentation coverage truly needs it.
5. For every new autonomy behavior, add both:
   - a happy-path test
   - a rerun, blocked, or recovery test
6. Treat idempotency and recovery as first-class acceptance criteria, not secondary polish.

## Assumptions And Defaults

- `python3 scripts/bootstrap_virtual_lab_env.py` is now the canonical readiness entrypoint for this workspace.
- `python3 scripts/bootstrap_virtual_lab_env.py --verify-only --format json` is the canonical non-remediating readiness check.
- The Deer Flow backend environment should now be treated as repo-managed and bootstrap-prepared, not as a manual shell prerequisite.
- The roadmap through Phase 6 is now implemented against the current validation and acceptance suite.

- `PLAN.md` is the workspace-level source of truth for full autonomy work.
- Full autonomy means agents own candidate approval and phase-promotion decisions.
- Operation mode is both daemonized and scheduled.
- Human review is optional and advisory, not required for normal progression.
- The lab stays CLI-first and repo-native even after Deer Flow becomes the persistent operator.
