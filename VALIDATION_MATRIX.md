# Virtual Lab Validation Matrix

This matrix turns the autonomy roadmap in [`TODO.md`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/TODO.md) and the implementation guide in [`PLAN.md`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/PLAN.md) into owned validation checks.

The canonical validation entrypoint remains [`scripts/validate_virtual_lab.py`](/Users/joelwang/Devs/Virtual-Agentic-LLM-Lab/scripts/validate_virtual_lab.py). Do not add one-off validation commands to docs or CI without routing them back through this runner.

Primary runner:

- `python3 scripts/validate_virtual_lab.py --layer fast`
- `python3 scripts/validate_virtual_lab.py --layer acceptance`
- `python3 scripts/validate_virtual_lab.py --layer all --format json`

Bootstrap and environment verification:

- `python3 scripts/bootstrap_virtual_lab_env.py`
- `python3 scripts/bootstrap_virtual_lab_env.py --verify-only --format json`

Validation layers:

- `fast`: environment readiness plus repo-local contract and tooling checks
- `acceptance`: full-loop cross-repo acceptance, idempotency, and recovery checks
- `all`: extended artifact-presentation and report-staging checks

## 1. Environment Readiness

This layer answers one question first: can the workspace operate at all on this machine?

Required checks:

- `uv` is available for Deer Flow backend validation
- Deer Flow backend dependencies expose the expected `pydantic` v2 APIs
- researcher imports cleanly
- innovator imports cleanly
- the bootstrap helper reports clear blocked vs ready states from one entrypoint

Canonical coverage:

- `deer-flow/backend/tests/test_virtual_lab_bootstrap.py`
- `deer-flow/backend/tests/test_virtual_lab_validation_runner.py`
- `python3 scripts/bootstrap_virtual_lab_env.py`
- `python3 scripts/validate_virtual_lab.py --layer fast --format json`

## 2. Full-Loop Acceptance

This layer proves the lab can complete one autonomous pass through the preserved cross-repo contract.

Required scenarios:

- Deer Flow can inspect or select a candidate
- Deer Flow can review and persist a decision through the researcher lifecycle boundary
- handoff export succeeds through the preserved researcher JSON contract
- innovator submission succeeds from that handoff
- a staged phase run succeeds and returns normalized result data
- Deer Flow stages a final report and presentable artifacts

Canonical coverage:

- `deer-flow/backend/tests/test_virtual_lab_validation.py`
- `deer-flow/backend/tests/test_lab_tools.py`
- `python3 scripts/validate_virtual_lab.py --layer acceptance`

## 3. Idempotency And Duplicate Protection

This layer proves repeated operation does not create duplicate or conflicting work.

Required scenarios:

- rerunning the autonomous loop reuses an already linked idea instead of resubmitting
- an active linked run blocks duplicate execution cleanly
- duplicate submission attempts are handled safely
- ambiguous candidate-to-idea links surface as blocked, not silently reused

Canonical coverage:

- `deer-flow/backend/tests/test_lab_tools.py`
- `deer-flow/backend/tests/test_virtual_lab_validation.py`
- `python3 scripts/validate_virtual_lab.py --layer acceptance`

## 4. Recovery And Resume

This layer proves the lab can stop and continue safely.

Required scenarios:

- interrupted workflows can be summarized and resumed or blocked cleanly
- staged reports and manifests preserve enough context for the next pass
- loop history and linkage state remain sufficient for later recovery
- repo-owned state is not corrupted by repeated orchestration attempts
- runtime heartbeat, lock, and pass-history artifacts stay consistent across one-shot, daemon, and scheduler execution

Canonical coverage:

- `deer-flow/backend/tests/test_lab_runtime.py`
- `deer-flow/backend/tests/test_lab_tools.py`
- `deer-flow/backend/tests/test_virtual_lab_validation.py`
- `python3 scripts/validate_virtual_lab.py --layer acceptance`

## 5. Hard Blocker Coverage

The validation story should focus on the obvious hard blockers only.

Required blockers:

- missing or invalid state
- unsupported phase
- originality failure
- active duplicate run
- concurrency ceiling
- attempt ceiling
- retry ceiling
- resource admission failure

Canonical coverage:

- `deer-flow/backend/tests/test_lab_runtime.py`
- `deer-flow/backend/tests/test_lab_tools.py`
- `deer-flow/backend/tests/test_lab_runner.py`
- `python3 scripts/validate_virtual_lab.py --layer fast`

Signals such as warning-only results, repair-recovered passes, downscaled runs, and ranking not-best-so-far should remain visible to agents, but they are not the primary autonomy blockers in the target operating model.

## 6. Artifact And Report Presentation

This layer proves Deer Flow stages the right outputs without leaking host paths as the primary user-facing artifact.

Required checks:

- copied summaries land in valid Deer Flow output paths
- presentable files use valid `/mnt/user-data/outputs/*` paths
- staged reports and manifests remain presentable after full-loop execution
- daemon and scheduler passes stage host-side artifacts under `.deerflow-lab/passes/<pass_id>/` with runtime status pointing at them

Canonical coverage:

- `deer-flow/backend/tests/test_lab_tools.py`
- `deer-flow/backend/tests/test_present_file_tool_core_logic.py`
- `deer-flow/backend/tests/test_virtual_lab_validation.py`
- `python3 scripts/validate_virtual_lab.py --layer all`

## Recommended Validation Order

1. `python3 scripts/bootstrap_virtual_lab_env.py`
2. `python3 scripts/validate_virtual_lab.py --layer fast --format json`
3. confirm no suite reports `blocked by environment`
4. `python3 scripts/validate_virtual_lab.py --layer acceptance --format json`
5. `python3 scripts/validate_virtual_lab.py --layer all --format json`
