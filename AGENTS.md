# AGENTS.md

See `CLAUDE.md` for the architecture overview and the canonical bootstrap/validation commands. This file captures Cursor Cloud specific operating notes.

## Cursor Cloud specific instructions

### Submodules (important)
- The three components (`auto-llm-researcher`, `auto-llm-innovator`, `deer-flow`) are git submodules. The startup update script populates them automatically, so they are already checked out at their pinned commits when a session begins.
- `deer-flow` is pinned to the **`joelhenwang/deer-flow` fork** (branch `joel-ai-lab`), **not** `bytedance/deer-flow`. The `lab_*` tools, the lab runtime, and the virtual-lab skill only exist in that fork. Cloning deer-flow from upstream bytedance will not contain the pinned commit.

### Services / how to run things
There is no long-running server in the default scope; the product is exercised through CLIs and the layered validation runner.
- Readiness + validation: use the commands in `CLAUDE.md` (`scripts/bootstrap_virtual_lab_env.py`, `scripts/validate_virtual_lab.py --layer fast|acceptance|all`).
- The validation runner invokes researcher/innovator tests with the **system `python3`** (`sys.executable`), so `pytest` must be importable by `/usr/bin/python3` (the update script installs it via `pip install --user pytest`). It is not in either repo's runtime deps.
- `auto-llm-researcher` and `auto-llm-innovator` are stdlib-only; run their CLIs/tests from the repo root with `PYTHONPATH=src` (e.g. `PYTHONPATH=src python3 -m auto_llm_researcher run`).
- `deer-flow/backend` is `uv`-managed; run its suites with `uv run pytest ... -q` and `PYTHONPATH=.` from `deer-flow/backend`. Lint with `uv run ruff check` (config in `deer-flow/backend/ruff.toml`).

### Non-obvious gotchas
- `auto-llm-researcher doctor` exits non-zero because the optional `opencode` binary is absent. This is expected — synthesis falls back to deterministic output and `... run` works without OpenCode (and fetches live arXiv when network is available).
- The innovator's originality gate rejects briefs that reference terms like `gpt-2`, `llama`, `mistral`, `transformer`, etc. Researcher deterministic-fallback handoffs reference GPT-2, so `innovator run` on those bundles raises `failed originality review`. The bundle still imports/compiles fine (`innovator submit` succeeds). To exercise the innovator runtime end-to-end, submit an original free-text brief that avoids those terms.
- Known pre-existing gaps at the pinned `deer-flow` commit (not environment problems, do not "fix" as setup): `skills/custom/virtual-llm-lab/` is missing, so 4 tests in `tests/test_virtual_lab_skill.py` fail (they are part of the `fast` and `all` validation layers); `uv run ruff check` also reports pre-existing lint findings in the lab package and tests. The `acceptance` validation layer (cross-repo full loop) passes cleanly.

### End-to-end "hello world" (cross-repo handoff)
```bash
# researcher: discover -> approve -> export handoff
cd auto-llm-researcher && PYTHONPATH=src python3 -m auto_llm_researcher run
PYTHONPATH=src python3 -m auto_llm_researcher candidates list
PYTHONPATH=src python3 -m auto_llm_researcher candidates review <id> --decision approve --note "demo"
PYTHONPATH=src python3 -m auto_llm_researcher candidates handoff <id>   # -> outputs/handoffs/<id>.json

# innovator: submit an original idea and run a smoke experiment
cd ../auto-llm-innovator
PYTHONPATH=src python3 -m auto_llm_innovator submit "<original brief avoiding gpt-2/llama/transformer>"
PYTHONPATH=src python3 -m auto_llm_innovator run idea-XXXX --phase smoke
```
