# LFM2.5 + VoyageAI + GLiNER2 RAG Lab — Phase 1 Plan

**Status:** Ready for implementation  
**Parent doc:** [`lfm-kg-rag-implementation-plan.md`](./lfm-kg-rag-implementation-plan.md)  
**Phase:** 1 — Skeleton CLI and external integration smoke tests  
**Target repo layout:** `lfm-kg-rag-lab/` (new top-level project directory in this workspace)  
**Workspace path:** `/workspace/lfm-kg-rag-lab/` (sibling to `auto-llm-researcher/`, `auto-llm-innovator/`, `deer-flow/`)

---

## 1. Purpose and scope

Phase 1 establishes a runnable project skeleton that proves every external dependency in the stack responds correctly from a single CLI entrypoint. The goal is not retrieval quality, indexing, or graph construction — it is **integration confidence** and a stable foundation for Phase 2 (vector RAG).

### 1.1 What Phase 1 must deliver

| Deliverable | Description |
|-------------|-------------|
| Project skeleton | `pyproject.toml`, package layout, `.env.example`, minimal README |
| Typed configuration | `pydantic-settings` loading secrets and defaults from `.env` |
| CLI `raglab ask` | `--backend vector\|graph\|hybrid` with graph/hybrid as explicit stubs |
| OpenRouter client | LFM2.5 chat completion via OpenAI-compatible SDK |
| Voyage embedder | Document and query embeddings with correct `input_type` |
| GLiNER2 smoke path | Local entity extraction on a fixed sample string |
| Smoke-test command | `raglab smoke` (or equivalent) that validates all three integrations |
| End-to-end prompt | One user prompt returns a grounded-style answer from LFM2.5 |

### 1.2 What Phase 1 explicitly does not deliver

- Document loading, chunking, or indexing (`index-docs` is Phase 2)
- Qdrant collection creation or vector search
- SQLite graph schema, normalization, or traversal
- HotpotQA ingest or evaluation harness
- Embedding cache, manifest, or scoring modules
- LangGraph agentic flows

Keeping these out of Phase 1 prevents scope creep and preserves clean phase gates.

### 1.3 Success gate (from parent plan)

```text
One prompt returns a response from LFM2.5 via OpenRouter.
```

Extended Phase 1 acceptance (recommended):

```bash
# All three integrations respond without crash
raglab smoke

# User-facing ask works for vector backend (no index required yet — uses inline context)
raglab ask "Summarize the sample context." --backend vector

# Graph and hybrid backends fail gracefully with a clear "not implemented" message
raglab ask "..." --backend graph
raglab ask "..." --backend hybrid
```

---

## 2. Design principles for Phase 1

1. **CLI-first.** Every integration is reachable from `raglab` commands; no notebook-only paths.
2. **Explicit over abstract.** Thin wrappers around Voyage, OpenRouter, and GLiNER2 — no premature LangChain chains for retrieval logic.
3. **Fail fast on config.** Missing API keys or invalid env values should produce actionable errors at startup, not mid-request stack traces.
4. **Stub with clarity.** Graph and hybrid backends return structured "Phase N required" messages rather than silent no-ops or fake results.
5. **Phase-2-ready seams.** File paths, config keys, and module boundaries must match the parent plan's target structure even if implementations are minimal.

### 2.1 Phase 1 runtime architecture

Phase 1 implements only the right-hand "generation" path plus integration probes. Retrieval is simulated with inline text.

```mermaid
flowchart TD
    subgraph cli [CLI]
        ask["raglab ask"]
        smoke["raglab smoke"]
    end

    subgraph config [Configuration]
        settings["config.Settings"]
    end

    subgraph retrieval_p1 [Retrieval — Phase 1]
        inline["InlineContextRetriever\n(sample.txt)"]
        stubs["Graph/Hybrid stubs\n(BackendNotReadyError)"]
    end

    subgraph clients [External clients]
        voyage["VoyageEmbedder"]
        gliner["GlinerExtractor"]
        lfm["OpenRouterLFM"]
    end

    subgraph gen [Generation]
        prompts["prompts.py"]
        answerer["Answerer"]
    end

    ask --> settings
    ask --> inline
    ask --> stubs
    ask --> prompts --> answerer --> lfm

    smoke --> settings
    smoke --> voyage
    smoke --> gliner
    smoke --> lfm
```

---

## 3. Repository bootstrap

### 3.1 Directory layout (Phase 1 subset)

Create only what Phase 1 needs; leave placeholder packages for later phases as empty `__init__.py` files where useful for import stability.

```text
lfm-kg-rag-lab/
  pyproject.toml
  README.md
  .env.example
  .gitignore
  data/
    raw/
      sample.txt                 # fixed demo corpus for smoke/ask without indexing
  src/raglab/
    __init__.py
    cli.py                       # Typer app + ask/smoke commands
    config.py                    # pydantic-settings Settings
    clients/
      __init__.py
      openrouter_client.py
      voyage_embedder.py
    extract/
      __init__.py
      gliner_extractor.py        # entity extraction only
      schemas.py                 # DEFAULT_ENTITY_SCHEMA constant
    generation/
      __init__.py
      prompts.py                 # system + user templates
      answerer.py                # orchestrates LLM call
    retrieval/
      __init__.py
      stubs.py                   # NotImplemented backends for graph/hybrid
  tests/
    test_config.py
    test_voyage_embedder_unit.py # mocked API
    test_openrouter_unit.py      # mocked API
    test_cli_smoke.py            # Typer runner, no live APIs by default
```

Deferred to Phase 2+ (do not create yet unless an empty package aids planning):

```text
ingest/, graph/, evaluation/, indexes/ (runtime-created), results/
```

### 3.2 `pyproject.toml`

Match parent plan §17 dependencies. Phase 1 actively uses:

```toml
[project]
name = "lfm-kg-rag-lab"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "typer[all]",
  "rich",
  "python-dotenv",
  "pydantic-settings",
  "openai",
  "voyageai",
  "gliner2[local]",
]

[project.optional-dependencies]
dev = ["pytest", "pytest-mock"]

[project.scripts]
raglab = "raglab.cli:app"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/raglab"]
```

Install locally:

```bash
cd lfm-kg-rag-lab
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"
```

Qdrant, LangChain, rapidfuzz, datasets, etc. are listed in the parent plan but **not required for Phase 1** — add them when the corresponding phase starts to keep the initial install fast and GLiNER2-focused.

### 3.3 `.env.example`

Copy from parent plan §6. Phase 1 reads all keys but only **requires** keys for commands invoked:

| Command | Required env |
|---------|--------------|
| `raglab smoke --skip-gliner` | `VOYAGE_API_KEY`, `OPENROUTER_API_KEY` |
| `raglab smoke` (full) | above + GLiNER2 model download on first run |
| `raglab ask --backend vector` | `OPENROUTER_API_KEY` (Voyage optional if using inline sample context only) |

Document this matrix in README.

### 3.4 `.gitignore`

```text
.env
.venv/
__pycache__/
*.pyc
.pytest_cache/
indexes/
results/
*.sqlite
```

---

## 4. Configuration module

**File:** `src/raglab/config.py`

### 4.1 Settings model

Use `pydantic-settings` `BaseSettings` with `model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")`.

Fields (defaults from parent plan):

| Field | Env var | Default | Phase 1 usage |
|-------|---------|---------|---------------|
| `voyage_api_key` | `VOYAGE_API_KEY` | — | smoke, optional ask |
| `openrouter_api_key` | `OPENROUTER_API_KEY` | — | ask, smoke |
| `openrouter_base_url` | `OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` | ask |
| `openrouter_model` | `OPENROUTER_MODEL` | `liquid/lfm-2.5-1.2b-instruct:free` | ask |
| `voyage_embed_model` | `VOYAGE_EMBED_MODEL` | `voyage-3.5-lite` | smoke |
| `voyage_output_dimension` | `VOYAGE_OUTPUT_DIMENSION` | `1024` | smoke |
| `gliner_model` | `GLINER2_MODEL` | `fastino/gliner2-base-v1` | smoke (prefer base for speed in CI) |

Phase 2+ fields (`QDRANT_PATH`, `GRAPH_DB_PATH`, chunk sizes, etc.) can be declared now with defaults for forward compatibility, but Phase 1 must not depend on them.

### 4.2 Validation helpers

```python
def require_openrouter(settings: Settings) -> None: ...
def require_voyage(settings: Settings) -> None: ...
```

Raise `typer.Exit(code=1)` with Rich-formatted messages listing the missing variable name and `.env.example` reference.

### 4.3 Tests

- Load settings from env monkeypatch
- Assert defaults when vars unset
- Assert `require_*` raises on empty key

---

## 5. Client implementations

### 5.1 Voyage embedder

**File:** `src/raglab/clients/voyage_embedder.py`

Implement exactly as specified in parent plan §7.1:

- `embed_documents(texts: list[str]) -> list[list[float]]` with `input_type="document"`
- `embed_query(text: str) -> list[float]` with `input_type="query"`
- Pass `output_dimension` on every call

**Phase 1 smoke behavior:**

1. Embed one document string and one query string
2. Assert embedding length equals `output_dimension`
3. Log first 3 dimensions and latency with Rich

**Unit tests:** mock `voyageai.Client.embed` and verify `input_type` is passed correctly for document vs query paths.

### 5.2 OpenRouter client

**File:** `src/raglab/clients/openrouter_client.py`

Implement as parent plan §7.3:

```python
class OpenRouterLFM:
    def answer(self, system_prompt: str, user_prompt: str, temperature: float = 0.1) -> str:
        ...
```

Include header `X-OpenRouter-Title: lfm-kg-rag-lab`.

**Error handling (Phase 1 minimum):**

- Catch `openai.APIStatusError` and surface status code + message
- Distinguish missing API key (local validation) vs 401/429 from provider

**Unit tests:** mock `OpenAI.chat.completions.create`, verify model, messages, temperature, headers.

### 5.3 GLiNER2 extractor

**Files:** `src/raglab/extract/schemas.py`, `src/raglab/extract/gliner_extractor.py`

- Move `DEFAULT_ENTITY_SCHEMA` to `schemas.py`
- `GlinerExtractor.extract_entities(text) -> dict[str, list[str]]`
- Lazy-load model on first use (avoid slow import at CLI startup)
- **Do not implement** `extract_relations` until Phase 3c — omit method or raise `NotImplementedError` with message

**Smoke sample text** (include in repo as constant or in `data/raw/sample.txt`):

```text
The National Science Foundation funded Project Alpha in 2020.
Researchers at Stanford University developed the retrieval system.
Expected impact: 15% improvement in multi-hop QA accuracy.
```

Expected entities (approximate): organization (NSF, Stanford University), project (Project Alpha), date (2020), metric (15%).

**CI note:** GLiNER2 model download is heavy. Default unit tests mock the model; mark live GLiNER test `@pytest.mark.integration` and skip in fast CI.

---

## 6. Generation layer (minimal)

**Files:** `src/raglab/generation/prompts.py`, `src/raglab/generation/answerer.py`

### 6.1 Prompts

Use parent plan §11 templates verbatim:

- System: grounded-answer instructions with abstention phrase
- User: question + retrieved context + bullet instructions

### 6.2 Answerer

```python
class Answerer:
    def __init__(self, client: OpenRouterLFM): ...

    def answer_question(
        self,
        question: str,
        context: str,
        temperature: float = 0.1,
    ) -> str: ...
```

Phase 1 passes **inline context** (sample file contents or `--context-path`) — no retriever yet.

---

## 7. Retrieval stubs

**File:** `src/raglab/retrieval/stubs.py`

```python
class BackendNotReadyError(Exception):
    backend: str
    phase: str
    hint: str
```

| Backend | Phase 1 behavior |
|---------|------------------|
| `vector` | Return inline/sample context via a `InlineContextRetriever` (temporary) |
| `graph` | Raise `BackendNotReadyError("graph", "3a", "Run build-graph after Phase 3a")` |
| `hybrid` | Raise `BackendNotReadyError("hybrid", "4", "Requires vector index + graph Layer 2")` |

`InlineContextRetriever` reads `data/raw/sample.txt` or accepts `--context-path`. This unblocks `raglab ask --backend vector` before Qdrant exists.

Document in CLI help that `--backend vector` in Phase 1 is **demo mode** until Phase 2 indexing lands.

---

## 8. CLI design

**File:** `src/raglab/cli.py`

Use Typer with Rich console.

Define a string enum for backends (Typer-compatible):

```python
class Backend(str, Enum):
    vector = "vector"
    graph = "graph"
    hybrid = "hybrid"
```

Structure:

```python
app = typer.Typer(name="raglab", help="LFM + Voyage + GLiNER2 RAG research lab")

@app.command()
def ask(
    prompt: str,
    backend: Backend = Backend.vector,
    top_k: int = 5,
    show_context: bool = False,
    context_path: Optional[Path] = None,
    temperature: float = 0.1,
): ...

@app.command()
def smoke(
    skip_gliner: bool = False,
    skip_voyage: bool = False,
    skip_openrouter: bool = False,
): ...
```

### 8.1 `raglab ask` flow

```text
1. Load Settings; require OpenRouter key
2. Resolve context:
     vector  → InlineContextRetriever (sample or --context-path)
     graph   → stub error with Rich panel explaining Phase 3a+
     hybrid  → stub error explaining Phase 4
3. Optional --show-context: print context in syntax-highlighted panel
4. Build prompts via generation.prompts
5. Call Answerer → print answer in Rich markdown panel
6. Exit 0
```

Options from parent plan that Phase 1 should **accept but ignore** (with debug log): `--top-k`, `--max-hops`, `--show-sources`, `--show-paths`, `--index-name`. Typer should not error on unknown future flags if added later; for now register them with help text "Phase 2+".

### 8.2 `raglab smoke` flow

Sequential checks with Rich progress:

| Step | Action | Pass criterion |
|------|--------|----------------|
| 1 | Config load | Settings instantiate |
| 2 | Voyage | embed 1 doc + 1 query; dim == 1024 |
| 3 | GLiNER2 | extract entities from sample; ≥1 entity total |
| 4 | OpenRouter | short completion ("Reply with OK") contains text |

Print summary table: component, status, latency_ms.

Exit code 1 if any non-skipped step fails.

### 8.3 UX requirements

- Use Rich for errors (red), success (green), and panels for answers
- Never print raw API keys
- `--help` on each command documents Phase 1 limitations

---

## 9. README (Phase 1 section)

Minimum README content:

1. One-paragraph project goal (compare vector vs graph vs hybrid RAG)
2. Prerequisites: Python 3.11+, uv, API keys
3. Setup: clone, `uv pip install -e .`, copy `.env.example` → `.env`
4. Quickstart:

```bash
raglab smoke
raglab ask "What organization funded the project?" --backend vector --show-context
```

5. Phase roadmap pointer to parent plan and this Phase 1 doc
6. Note that graph/hybrid are stubs until later phases

---

## 10. Testing strategy

### 10.1 Test pyramid

| Layer | Scope | Live APIs |
|-------|-------|-----------|
| Unit | config, clients (mocked), prompts, stubs | No |
| CLI | Typer `CliRunner` for ask/smoke with mocks | No |
| Integration | optional `tests/integration/` | Yes, gated |

Run fast tests:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 pytest tests/ -m "not integration"
```

### 10.2 Required test cases

1. `test_config.py` — defaults, env override, require helpers
2. `test_voyage_embedder_unit.py` — input_type document vs query
3. `test_openrouter_unit.py` — message assembly
4. `test_gliner_extractor_unit.py` — mock model returns parsed dict
5. `test_cli_smoke.py` — smoke passes with all clients mocked
6. `test_cli_ask.py` — vector path returns answer; graph/hybrid exit nonzero with message
7. `test_gliner_extractor_unit.py` — mock model returns parsed entity dict

### 10.3 Manual acceptance checklist

Before marking Phase 1 complete, run on a machine with real keys:

- [ ] `raglab smoke` all green
- [ ] `raglab ask "..." --backend vector --show-context` returns coherent answer citing context
- [ ] `raglab ask "..." --backend graph` prints Phase 3a message, exit 1
- [ ] `raglab ask "..." --backend hybrid` prints Phase 4 message, exit 1
- [ ] Cold GLiNER2 first run completes (model cache warmed)

---

## 11. Implementation sequence

Execute in order to minimize blocked work:

| Step | Task | Owner output | Blocked by |
|------|------|--------------|------------|
| 1 | Create `lfm-kg-rag-lab/` tree + pyproject + gitignore | installable package | — |
| 2 | Implement `config.py` + tests | settings load | 1 |
| 3 | Implement `voyage_embedder.py` + unit tests | Voyage wrapper | 2 |
| 4 | Implement `openrouter_client.py` + unit tests | LFM client | 2 |
| 5 | Implement `schemas.py` + `gliner_extractor.py` | GLiNER wrapper | 1 |
| 6 | Implement `prompts.py` + `answerer.py` | generation | 4 |
| 7 | Implement `retrieval/stubs.py` + inline retriever | context source | — |
| 8 | Implement `cli.py` (`smoke`, `ask`) | working CLI | 3–7 |
| 9 | Add `data/raw/sample.txt` + README | docs | 8 |
| 10 | Manual smoke with live APIs | signed-off gate | 8 |
| 11 | Optional: wire into workspace validation | future | — |

Estimated touch count: ~15 files, ~800–1200 LOC including tests.

---

## 12. Risks and mitigations (Phase 1 specific)

| Risk | Impact | Mitigation |
|------|--------|------------|
| OpenRouter free tier rate limits | smoke/ask fails intermittently | Retry once on 429; document backoff; use minimal prompt in smoke |
| Voyage key billing / quota | smoke fails | `--skip-voyage` flag; clear error message |
| GLiNER2 model download size/time | slow first run, CI failure | Default to `gliner2-base-v1` in docs; mock in unit tests; `@pytest.mark.integration` for live |
| Typer + Rich version drift | CLI rendering bugs | Pin minimum versions in pyproject |
| Phase 1 vector ask confused with real RAG | false confidence | README + CLI help label as "inline demo context" |
| Secrets committed | security | `.gitignore` `.env`; review before push |

---

## 13. Phase 1 → Phase 2 handoff

Phase 2 replaces `InlineContextRetriever` with real vector retrieval. Preserve these seams:

| Module | Phase 1 | Phase 2 change |
|--------|---------|----------------|
| `cli.py` `ask` | inline context | call `vector_retriever.py` |
| `config.py` | optional Qdrant paths | enforce index paths |
| `clients/voyage_embedder.py` | smoke only | indexing + retrieval |
| `retrieval/` | stubs + inline | add `vector_retriever.py`, embedding cache |
| New commands | — | `index-docs` |

**Handoff criteria:** Phase 1 PR merged with passing unit tests + documented manual smoke success. Phase 2 branch starts by adding `ingest/` and Qdrant without renaming public CLI flags.

---

## 14. Acceptance criteria (definition of done)

Phase 1 is **done** when all of the following hold:

1. **Install:** `uv pip install -e ".[dev]"` succeeds in `lfm-kg-rag-lab/`
2. **Unit tests:** fast pytest suite passes without network
3. **Smoke:** `raglab smoke` passes with real API keys (all components)
4. **Ask:** `raglab ask "<question>" --backend vector` returns an LFM2.5-generated answer using sample context
5. **Stubs:** graph and hybrid backends fail with explicit phase messages (not tracebacks)
6. **Docs:** README quickstart + this plan linked from parent plan §14 Phase 1
7. **No scope leak:** no Qdrant, SQLite graph, or eval code committed

---

## 15. Self-review notes

### 15.1 Gaps identified and addressed in this document

| Gap in parent plan §14 | Resolution in this plan |
|------------------------|-------------------------|
| No project bootstrap steps | §3 repository bootstrap with exact tree |
| "graph/hybrid can stub" underspecified | §7 structured `BackendNotReadyError` + CLI behavior |
| Vector ask before index exists | §7 `InlineContextRetriever` demo mode |
| No smoke-test command | §8.2 dedicated `raglab smoke` |
| GLiNER2 CI/heaviness unmentioned | §5.3 + §10 integration test marking |
| Testing not mentioned for Phase 1 | §10 full strategy |
| Dependency subset unclear | §3.2 Phase 1 minimal deps vs full list |
| Handoff to Phase 2 implicit | §13 explicit seam table |

### 15.2 Open decisions (defaults chosen)

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Separate repo directory vs workspace root | `lfm-kg-rag-lab/` subdirectory | Matches parent plan §4; keeps virtual lab workspace clean |
| Default GLiNER model in smoke | `gliner2-base-v1` for CI; `large-v1` in `.env.example` | Balance speed vs quality |
| Register Phase 2 CLI flags early? | Yes, ignored with help text | Avoid breaking CLI changes in Phase 2 |
| Add `raglab smoke` vs only `ask` | Add `smoke` | Faster iteration for API debugging |

### 15.3 Follow-up after Phase 1 merge

1. ~~Add link from parent plan §14 Phase 1 to this document~~ (done in same PR as this plan)
2. Begin Phase 2 plan using same document structure
3. Optionally add `lfm-kg-rag-lab` to workspace bootstrap script (out of Phase 1 scope)

### 15.4 Self-review revisions (this document)

| Issue found | Fix applied |
|-------------|-------------|
| Typo in test case description | Corrected "exit nonzero" wording |
| Missing `test_gliner_extractor_unit.py` in checklist | Added to §10.2 and Appendix B |
| `--context` vs `--context-path` inconsistency | Standardized on `--context-path` |
| No Phase 1 architecture diagram | Added §2.1 mermaid flow |
| Workspace location ambiguous | Added workspace path at document header |
| `Backend` enum unspecified | Added §8 enum snippet |

---

## Appendix A — Reference command transcript (expected)

```bash
$ cd lfm-kg-rag-lab && cp .env.example .env
# edit .env with keys

$ raglab smoke
┌──────────────────┬────────┬─────────────┐
│ Component        │ Status │ Latency (ms)│
├──────────────────┼────────┼─────────────┤
│ config           │ OK     │ 1           │
│ voyage           │ OK     │ 420         │
│ gliner2          │ OK     │ 3100        │
│ openrouter       │ OK     │ 890         │
└──────────────────┴────────┴─────────────┘

$ raglab ask "What organization funded the project?" --backend vector --show-context
╭─ Retrieved Context ─────────────────────────────────╮
│ The National Science Foundation funded Project ...  │
╰─────────────────────────────────────────────────────╯
╭─ Answer ────────────────────────────────────────────╮
│ The National Science Foundation (NSF) funded the    │
│ project.                                            │
│ Evidence:                                           │
│ - chunk/sample.txt — "NSF funded Project Alpha"     │
╰─────────────────────────────────────────────────────╯

$ raglab ask "..." --backend graph
Error: Graph backend requires Phase 3a (entity-linked graph).
Hint: complete Phase 2 indexing, then implement build-graph.
```

---

## Appendix B — File creation checklist

- [ ] `lfm-kg-rag-lab/pyproject.toml`
- [ ] `lfm-kg-rag-lab/.env.example`
- [ ] `lfm-kg-rag-lab/.gitignore`
- [ ] `lfm-kg-rag-lab/README.md`
- [ ] `lfm-kg-rag-lab/data/raw/sample.txt`
- [ ] `lfm-kg-rag-lab/src/raglab/__init__.py`
- [ ] `lfm-kg-rag-lab/src/raglab/config.py`
- [ ] `lfm-kg-rag-lab/src/raglab/cli.py`
- [ ] `lfm-kg-rag-lab/src/raglab/clients/openrouter_client.py`
- [ ] `lfm-kg-rag-lab/src/raglab/clients/voyage_embedder.py`
- [ ] `lfm-kg-rag-lab/src/raglab/extract/schemas.py`
- [ ] `lfm-kg-rag-lab/src/raglab/extract/gliner_extractor.py`
- [ ] `lfm-kg-rag-lab/src/raglab/generation/prompts.py`
- [ ] `lfm-kg-rag-lab/src/raglab/generation/answerer.py`
- [ ] `lfm-kg-rag-lab/src/raglab/retrieval/stubs.py`
- [ ] `lfm-kg-rag-lab/tests/test_config.py`
- [ ] `lfm-kg-rag-lab/tests/test_voyage_embedder_unit.py`
- [ ] `lfm-kg-rag-lab/tests/test_openrouter_unit.py`
- [ ] `lfm-kg-rag-lab/tests/test_gliner_extractor_unit.py`
- [ ] `lfm-kg-rag-lab/tests/test_cli_smoke.py`
- [ ] `lfm-kg-rag-lab/tests/test_cli_ask.py`
- [ ] `lfm-kg-rag-lab/src/raglab/clients/__init__.py`
- [ ] `lfm-kg-rag-lab/src/raglab/retrieval/__init__.py`
