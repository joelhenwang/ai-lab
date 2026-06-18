# LFM2.5 + VoyageAI + GLiNER2 RAG Lab — Implementation Plan

## 0. Goal

Build a small but serious local-first RAG research project that lets you compare **Vector RAG** vs **Graph-based RAG** vs **Hybrid RAG** from the command line.

The project should answer prompts like:

```bash
raglab ask "What organization funded the project and what was the expected impact?" --backend vector
raglab ask "What organization funded the project and what was the expected impact?" --backend graph
raglab ask "What organization funded the project and what was the expected impact?" --backend hybrid
```

The stack is:

- **Embeddings:** VoyageAI API
- **Generator LLM:** LFM2.5-1.2B-Instruct through OpenRouter
- **Information extraction:** GLiNER2 locally on CPU
- **Vector DB:** Qdrant local persistent mode
- **Graph store:** SQLite + NetworkX export/import
- **Frameworks:** LangChain for components; LangGraph later for conditional RAG flows
- **CLI:** Typer + Rich

### Research hypothesis

The first target is not to reproduce every detail of the paper. The first target is to test its most useful claim:

> A graph that stores only entities and relations is often too lossy for RAG. A graph that keeps textual chunks attached to nodes should perform much better.

### Graph retrieval depth (core design constraint)

Entity → chunk lookup alone is **not** sufficient graph RAG. It overlaps heavily with entity-filtered vector search and cannot support multi-hop questions.

Graph retrieval only beats vector when the system can:

1. **Walk structure between entities** (not just match query entities to chunks)
2. **Land on chunk text** at the end of every path (structure finds candidates; chunks provide evidence)

This plan uses a **three-layer graph**, built incrementally:

```text
Layer 1 (Phase 3a): Entity ──mentioned_in──► Chunk
Layer 2 (Phase 3b): Entity ──co_occurs_with──► Entity   [same chunk, weighted]
Layer 3 (Phase 3c): Entity ──relates_to──────► Entity     [GLiNER2 relation extraction]
```

**Layer 2 is required before running the main HotpotQA comparison.** Without co-occurrence edges and 2-hop traversal, graph mode will look artificially weak.

---

## 1. External API and model assumptions

### VoyageAI embeddings

Use VoyageAI for both document and query embeddings. The important detail is to use the correct `input_type`:

- `input_type="document"` when embedding chunks for storage
- `input_type="query"` when embedding the user prompt

Voyage's embedding docs recommend using `query` and `document` input types for retrieval/search because the API prepends retrieval-specific prompts internally.

Recommended default:

```text
model            = voyage-3.5-lite or voyage-4-lite
output_dimension = 1024
output_dtype     = float
```

Start with `voyage-3.5-lite` or `voyage-4-lite` for cost and speed. Move to `voyage-3.5`, `voyage-4`, or `voyage-4-large` only when the pipeline is stable.

### OpenRouter + LFM2.5

Use OpenRouter's OpenAI-compatible endpoint:

```text
base_url = https://openrouter.ai/api/v1
model    = liquid/lfm-2.5-1.2b-instruct:free
```

OpenRouter supports `/api/v1/chat/completions`, and most OpenAI SDK clients can work by changing the base URL.

### GLiNER2

Use GLiNER2 locally for CPU-first extraction:

```bash
uv pip install "gliner2[local]"
```

Use `fastino/gliner2-large-v1` if latency is acceptable. Use `fastino/gliner2-base-v1` if you need faster indexing.

GLiNER2 roles in this project:

| Phase | GLiNER2 use |
|-------|-------------|
| 3a–3b | Entity extraction per chunk and per query |
| 3c | Relation extraction per chunk (small schema) |
| Later | Optional chunk classification |

GLiNER2 is not the answer model. It is the **graph-construction assistant**.

---

## 2. Architecture

```text
                  ┌────────────────────────────┐
                  │          CLI Prompt         │
                  │ raglab ask "..." --backend │
                  └──────────────┬─────────────┘
                                 │
                                 ▼
                    ┌────────────────────────┐
                    │ Query Orchestrator      │
                    │ chooses vector/graph    │
                    └───────┬────────┬───────┘
                            │        │
                ┌───────────▼───┐    │
                │ Vector RAG     │    │
                │ Qdrant + Voyage│    │
                └───────────┬───┘    │
                            │        │
                            │   ┌────▼───────────────────────┐
                            │   │ Graph RAG                   │
                            │   │ GLiNER2 + SQLite              │
                            │   │ 2-hop traversal:              │
                            │   │   entity → co_occur → chunk   │
                            │   │   entity → relates_to → chunk │
                            │   └────┬──────────────────────────┘
                            │        │
                            └────┬───┘
                                 ▼
                    ┌────────────────────────┐
                    │ Context Builder         │
                    │ chunks + paths + facts  │
                    └──────────┬─────────────┘
                               ▼
                    ┌────────────────────────┐
                    │ LFM2.5 via OpenRouter   │
                    │ grounded answer         │
                    └────────────────────────┘
```

Every retrieval path must terminate at **chunk nodes with full text**. Entity labels and relation triples guide traversal; chunk text is always the evidence passed to the generator.

---

## 3. Retrieval modes

### 3.1 `--backend vector`

Use only semantic similarity over chunk embeddings.

```text
prompt → Voyage query embedding → Qdrant search → top-k chunks → LFM answer
```

Use this as the baseline.

### 3.2 `--backend graph`

Use GLiNER2 to extract entities from the prompt, then traverse the local graph with **2-hop expansion**.

```text
prompt
  → GLiNER2 query entity extraction
  → normalize entities
  → Layer 1: lookup chunks via mentioned_in (hop 0)
  → Layer 2: expand via co_occurs_with neighbors (hop 1)
  → Layer 3: expand via relates_to edges (hop 1–2, when available)
  → collect chunk nodes at path endpoints
  → score chunks (combined heuristic, see §9)
  → graph context: paths + entities + chunk text
  → LFM answer
```

This is the main test of the paper's idea. Phase 3b (co-occurrence) must be complete before treating graph results as meaningful.

### 3.3 `--backend hybrid`

Combine vector anchoring with graph expansion. Do not treat hybrid as a naive union.

```text
prompt
  → vector top-k′ (anchor, e.g. 8)
  → graph 2-hop expansion top-k″ (e.g. 8)
  → merge + deduplicate by chunk_id
  → rerank by combined score (§9)
  → truncate to final --top-k (e.g. 5)
  → LFM answer
```

Vector covers paraphrase and extraction misses. Graph covers entity bridges vector misses.

---

## 4. Project structure

```text
lfm-kg-rag-lab/
  pyproject.toml
  README.md
  .env.example
  data/
    raw/
    processed/
  indexes/
    qdrant/
    graph.sqlite
    embed_cache.sqlite
    manifest.json              # ties vector + graph to same chunk set
  results/                     # eval JSONL output
  src/raglab/
    __init__.py
    cli.py
    config.py
    clients/
      openrouter_client.py
      voyage_embedder.py
    ingest/
      loaders.py
      chunking.py
      index_vector.py
      index_graph.py
      manifest.py              # index versioning and staleness checks
      hotpotqa_ingest.py       # benchmark corpus bridge
    extract/
      gliner_extractor.py
      schemas.py
      normalize.py
    graph/
      schema.py                # SQLite DDL
      store.py                 # insert/query helpers
      cooccurrence.py          # Layer 2 edge builder
      relations.py             # Layer 3 edge builder (Phase 3c)
    retrieval/
      vector_retriever.py
      graph_retriever.py
      hybrid_retriever.py
      context_builder.py
      scoring.py               # shared chunk scoring
    generation/
      prompts.py
      answerer.py
    evaluation/
      datasets.py
      metrics.py
      run_eval.py
  tests/
    test_normalize.py
    test_cooccurrence.py
    test_graph_traversal.py
    test_context_builder.py
    test_scoring.py
```

---

## 5. CLI design

Use Typer. The CLI should be simple and research-friendly.

### Main user-facing command

```bash
raglab ask "<prompt>" --backend vector
raglab ask "<prompt>" --backend graph
raglab ask "<prompt>" --backend hybrid
```

Options:

```text
--backend vector|graph|hybrid   Retrieval strategy
--top-k 5                       Final chunks passed to generator
--max-hops 2                    Graph traversal depth (default 2)
--show-context                  Print retrieved context before answering
--show-sources                  Print chunk IDs, scores, and graph paths
--show-paths                    Print entity traversal paths (graph/hybrid only)
--index-name default            Qdrant collection / graph namespace
--temperature 0.1               Generation temperature
```

### Indexing commands

```bash
raglab index-docs --path data/raw --index-name default
raglab build-graph --index-name default [--with-relations]
raglab inspect-graph --index-name default --limit 20
raglab inspect-graph --index-name default --entity "NSF" --show-paths
```

`index-docs` writes the vector index and a manifest. `build-graph` reads the same chunked corpus from the manifest and refuses to run if chunking or embed settings have changed.

### Benchmark ingest

```bash
raglab ingest-hotpotqa --split validation --limit 50 --index-name hotpotqa_50
```

This command:

1. Loads HotpotQA supporting paragraphs per question
2. Indexes them under stable `doc_id`s
3. Builds the graph (Layers 1–2 minimum)
4. Writes a manifest scoped to that benchmark corpus

Eval must only run against corpora created by `index-docs` or `ingest-hotpotqa`.

### Evaluation commands

```bash
raglab eval --dataset hotpotqa --backend vector --limit 50 --index-name hotpotqa_50
raglab eval --dataset hotpotqa --backend graph  --limit 50 --index-name hotpotqa_50
raglab eval --dataset hotpotqa --backend hybrid --limit 50 --index-name hotpotqa_50
```

---

## 6. Configuration

Use `.env` for secrets.

```bash
# .env.example
VOYAGE_API_KEY="your-voyage-key"
OPENROUTER_API_KEY="your-openrouter-key"
OPENROUTER_BASE_URL="https://openrouter.ai/api/v1"
OPENROUTER_MODEL="liquid/lfm-2.5-1.2b-instruct:free"
VOYAGE_EMBED_MODEL="voyage-3.5-lite"
VOYAGE_OUTPUT_DIMENSION="1024"
QDRANT_PATH="indexes/qdrant"
GRAPH_DB_PATH="indexes/graph.sqlite"
EMBED_CACHE_PATH="indexes/embed_cache.sqlite"
GLINER2_MODEL="fastino/gliner2-large-v1"
CHUNK_SIZE="900"
CHUNK_OVERLAP="120"
GRAPH_MAX_HOPS="2"
GRAPH_HUB_DEGREE_CAP="50"
FUZZY_ENTITY_THRESHOLD="85"
```

Use `pydantic-settings` so the whole project has one typed config source.

On startup, validate that the Qdrant collection metadata matches `VOYAGE_EMBED_MODEL` and `VOYAGE_OUTPUT_DIMENSION`. Refuse to search against a mismatched index.

---

## 7. Core implementation components

### 7.1 Voyage embedder

Make a small wrapper instead of hiding behavior behind LangChain. Explicit control over `input_type` is required.

```python
# src/raglab/clients/voyage_embedder.py

from typing import Literal
import voyageai


class VoyageEmbedder:
    """
    Small wrapper around VoyageAI embeddings.

    - document embeddings use input_type="document"
    - query embeddings use input_type="query"
    """

    def __init__(self, api_key: str, model: str, output_dimension: int = 1024):
        self.client = voyageai.Client(api_key=api_key)
        self.model = model
        self.output_dimension = output_dimension

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        response = self.client.embed(
            texts,
            model=self.model,
            input_type="document",
            output_dimension=self.output_dimension,
        )
        return response.embeddings

    def embed_query(self, text: str) -> list[float]:
        response = self.client.embed(
            [text],
            model=self.model,
            input_type="query",
            output_dimension=self.output_dimension,
        )
        return response.embeddings[0]
```

### 7.2 Embedding cache

Cache embeddings locally to make eval reruns cheap.

```text
Key:   (model, output_dimension, input_type, sha256(text))
Value: embedding vector + timestamp
Store: indexes/embed_cache.sqlite
```

Batch document embeddings during indexing. Check cache before every Voyage API call.

### 7.3 OpenRouter client

Use the OpenAI SDK pointed at OpenRouter.

```python
# src/raglab/clients/openrouter_client.py

from openai import OpenAI


class OpenRouterLFM:
  def __init__(self, api_key: str, base_url: str, model: str):
      self.client = OpenAI(api_key=api_key, base_url=base_url)
      self.model = model

  def answer(self, system_prompt: str, user_prompt: str, temperature: float = 0.1) -> str:
      response = self.client.chat.completions.create(
          model=self.model,
          temperature=temperature,
          messages=[
              {"role": "system", "content": system_prompt},
              {"role": "user", "content": user_prompt},
          ],
          extra_headers={"X-OpenRouter-Title": "lfm-kg-rag-lab"},
      )
      return response.choices[0].message.content
```

### 7.4 GLiNER2 extractor

```python
# src/raglab/extract/gliner_extractor.py

from gliner2 import GLiNER2


DEFAULT_ENTITY_SCHEMA = {
    "person": "Named people, founders, researchers, authors, employees, or characters",
    "organization": "Companies, universities, agencies, labs, teams, or institutions",
    "location": "Countries, cities, regions, buildings, or physical places",
    "project": "Named projects, products, grants, proposals, or systems",
    "technology": "Software, models, APIs, frameworks, algorithms, or technical methods",
    "date": "Years, dates, months, deadlines, or time periods",
    "metric": "Numbers, percentages, money, quantities, scores, or measurements",
    "event": "Named events, competitions, launches, programs, or milestones",
}

DEFAULT_RELATION_SCHEMA = {
    "funded_by": "organization or person that funded a project or grant",
    "employed_by": "person employed by or affiliated with an organization",
    "located_in": "entity located in a place",
    "part_of": "project or entity part of a larger program or organization",
    "developed_by": "technology, product, or system developed by org or person",
}


class GlinerExtractor:
    def __init__(self, model_name: str):
        self.model = GLiNER2.from_pretrained(model_name)

    def extract_entities(self, text: str) -> dict[str, list[str]]:
        result = self.model.extract_entities(text, DEFAULT_ENTITY_SCHEMA)
        return result.get("entities", {})

    def extract_relations(self, text: str) -> list[dict]:
        # Phase 3c only. Returns [{source, relation, target, span, confidence}, ...]
        ...
```

### 7.5 Entity normalization

Graph retrieval lives or dies on normalization. Implement explicit v1 rules in `normalize.py`:

```text
1. lowercase + strip leading/trailing whitespace
2. collapse internal whitespace
3. remove surrounding quotes and most punctuation (keep digits and $%)
4. optional fuzzy match via rapidfuzz (threshold from FUZZY_ENTITY_THRESHOLD)
5. type-aware handling:
   - date: normalize common formats (e.g. "2020", "year 2020")
   - metric: strip currency symbols, normalize "2M" / "2 million"
6. store alias table when fuzzy match links two surface forms
```

---

## 8. Graph schema

### Nodes

```text
nodes
  id              TEXT PRIMARY KEY
  type            TEXT              # entity | chunk
  label           TEXT              # display name
  normalized      TEXT              # lowercase normalized name (entities only)
  entity_type     TEXT              # person | organization | ...
  text            TEXT              # full chunk text (chunks only)
  metadata_json   TEXT
```

### Edges

```text
edges
  source_id       TEXT
  target_id       TEXT
  relation        TEXT              # mentioned_in | co_occurs_with | relates_to
  weight          REAL
  metadata_json   TEXT              # chunk_ids, evidence_span, confidence

  PRIMARY KEY (source_id, target_id, relation)
```

### Edge semantics

| Relation | Direction | Layer | Purpose |
|----------|-----------|-------|---------|
| `mentioned_in` | Entity → Chunk | 1 | Direct entity mention in chunk |
| `co_occurs_with` | Entity ↔ Entity | 2 | Entities appearing in same chunk; `weight` = count |
| `relates_to` | Entity → Entity | 3 | GLiNER2-extracted relation; metadata includes `chunk_id`, `relation_type` |

### Co-occurrence guardrails

When building `co_occurs_with` edges during indexing:

- Increment `weight` for each co-occurring pair within a chunk
- Store up to 20 supporting `chunk_ids` in edge metadata
- Skip pairs where either entity exceeds `GRAPH_HUB_DEGREE_CAP` total neighbors (post-pass prune)
- Optional: only link type-compatible pairs (e.g. `organization↔project`, `person↔organization`)

---

## 9. Indexing pipeline

### Step 0: Manifest

Every index operation writes `indexes/manifest.json`:

```json
{
  "index_name": "default",
  "created_at": "2026-06-18T12:00:00Z",
  "chunk_size": 900,
  "chunk_overlap": 120,
  "voyage_model": "voyage-3.5-lite",
  "voyage_output_dimension": 1024,
  "gliner_model": "fastino/gliner2-large-v1",
  "graph_layers": ["mentioned_in", "co_occurs_with"],
  "doc_count": 42,
  "chunk_count": 318
}
```

`build-graph` checks manifest compatibility before running. `ask` and `eval` warn if vector and graph manifests diverge.

### Step 1: Load documents

Start with Markdown and TXT. PDF is out of scope for MVP.

Metadata per document:

```text
source_path, file_name, doc_id, page_number (if available)
```

### Step 2: Chunk documents

```text
chunk_size    = 700–1000 tokens (default 900)
chunk_overlap = 100–150 tokens (default 120)
```

Tiny chunks lose relations during extraction. Huge chunks become noisy.

### Step 3: Vector index

For each chunk:

1. Check embedding cache; embed with Voyage `input_type="document"` on miss
2. Store vector in Qdrant with collection metadata: `voyage_model`, `output_dimension`
3. Store payload: `chunk_id`, `doc_id`, `source_path`, `title`, `text`

### Step 4: Graph index

For each chunk:

**Layer 1 — entity → chunk**

1. Extract entities with GLiNER2
2. Normalize entity names
3. Upsert `Chunk` node (id = `chunk_id`, text = full chunk)
4. Upsert `Entity` nodes
5. Add `mentioned_in` edges: Entity → Chunk

**Layer 2 — co-occurrence (Phase 3b, required before benchmark)**

6. For every entity pair in the chunk, upsert `co_occurs_with` edge with `weight += 1`

**Layer 3 — relations (Phase 3c, optional flag)**

7. When `--with-relations` is set, extract relations per chunk
8. Add `relates_to` edges with `relation_type` and `chunk_id` in metadata

---

## 10. Retrieval and scoring

### Vector retriever

```text
prompt → Voyage query embedding → Qdrant top-k → chunks
```

### Graph retriever (2-hop traversal)

```text
prompt
  → GLiNER2 query entities → normalize → match graph nodes (exact + fuzzy)
  → hop 0: chunks via mentioned_in on matched entities
  → hop 1: neighbors via co_occurs_with → their chunks via mentioned_in
  → hop 2: neighbors via relates_to (Phase 3c) → chunks from edge metadata + mentioned_in
  → deduplicate chunks
  → score and rank
```

Traversal limits:

- Default `--max-hops 2`
- Do not expand through hub entities above `GRAPH_HUB_DEGREE_CAP`
- Apply distance decay (see scoring)

### Combined chunk score

```text
chunk_score =
    3.0 * exact_query_entity_match
  + 2.0 * co_occur_neighbor_match
  + 2.5 * relation_path_match          # Phase 3c
  + 1.0 * voyage_similarity(query, chunk_text)
  + 0.5 * log(1 + co_occurs_with_weight)

  × 0.7 ^ (hop_distance - 1)             # distance decay beyond hop 1
  ÷ log(1 + entity_degree)               # hub penalty for high-degree entities
```

Keep scoring in `scoring.py` so vector, graph, and hybrid share one implementation.

### Retrieval result objects

```python
RetrievedChunk(
    chunk_id="...",
    text="...",
    score=0.83,
    source="vector" | "graph" | "hybrid",
    hop_distance=1,
    metadata={...},
)

GraphPath(
    nodes=["NSF", "Project Alpha", "chunk_42"],
    edges=["co_occurs_with", "mentioned_in"],
    score=0.71,
)
```

`--show-sources` prints chunk IDs, scores, and hop distance. `--show-paths` prints `GraphPath` traces for debugging.

### Hybrid retriever

```text
vector_chunks = vector_retrieve(prompt, top_k_prime=8)
graph_chunks  = graph_retrieve(prompt, top_k_prime=8)
merged        = deduplicate by chunk_id
reranked      = sort_by(chunk_score)
final         = top --top-k
```

---

## 11. Prompting LFM2.5

Use a strict grounded-answer prompt.

```text
You are a careful RAG assistant.
Answer only using the provided context.
If the answer is not present in the context, say: "I don't know based on the provided context."
Do not use outside knowledge.
Cite chunk IDs when possible.
```

User prompt template:

```text
Question:
{question}

Retrieved context:
{context}

Instructions:
- Give a direct answer first.
- Then give short evidence bullets with chunk IDs.
- Mention uncertainty if the context is incomplete.
```

LFM2.5 is small. Keep context concise: retrieve fewer but higher-quality chunks. Prefer `--top-k 5` over large context windows.

---

## 12. Benchmark path

### MVP benchmark: HotpotQA

HotpotQA tests multi-hop reasoning and supporting evidence. It requires an explicit corpus bridge — do not eval against an empty or unrelated index.

```bash
raglab ingest-hotpotqa --split validation --limit 50 --index-name hotpotqa_50
raglab eval --dataset hotpotqa --backend vector --limit 50 --index-name hotpotqa_50
raglab eval --dataset hotpotqa --backend graph  --limit 50 --index-name hotpotqa_50
raglab eval --dataset hotpotqa --backend hybrid --limit 50 --index-name hotpotqa_50
```

### Answer-quality metrics

```text
exact_match
fuzzy_match
contains_gold_answer
i_dont_know_rate
average_context_tokens
latency_ms
failure_reason
```

### Retrieval-depth metrics (new — isolate graph value)

```text
recall_at_k              # gold supporting facts present in retrieved chunks
bridge_hit_rate          # for 2-hop questions: retrieval includes a chunk linking both hop entities
avg_hop_distance         # among graph-retrieved chunks
path_count               # number of GraphPath objects per query
```

If `bridge_hit_rate` rises but `exact_match` does not, the bottleneck is generation or context formatting — not graph traversal.

### Later benchmark: RAGBench or RGB

Add when you want faithfulness, context relevance, answer relevance, noise robustness, and abstention evaluation.

---

## 13. LangChain and LangGraph usage

### LangChain (components only)

Good use cases:

- document loaders
- text splitters
- optional wrappers for embeddings/vector stores
- prompt templates
- LangSmith tracing later

Do not force retrieval logic into LangChain chains. Keep graph traversal and scoring as readable Python.

### LangGraph (Phase 6 only)

Add after vector, graph (3b), and hybrid are stable:

```text
retrieve → grade context → if bad: rewrite query → retrieve again → answer
```

---

## 14. Implementation phases

### Phase 1 — Skeleton CLI

**Detailed plan:** [`lfm-kg-rag-phase-1-plan.md`](./lfm-kg-rag-phase-1-plan.md)

Deliverables:

- `raglab ask "..." --backend vector|graph|hybrid` (graph/hybrid can stub)
- config loading from `.env`
- OpenRouter call working
- Voyage embedding call working
- GLiNER2 local extraction smoke test

Success:

```text
One prompt returns a response from LFM2.5 via OpenRouter.
```

### Phase 2 — Vector RAG

Deliverables:

- document loader + chunker
- embedding cache
- Qdrant persistent index with collection metadata
- manifest writer
- vector retrieval

Success:

```bash
raglab index-docs --path data/raw --index-name default
raglab ask "..." --backend vector --show-sources
```

### Phase 3a — Entity-linked graph (Layer 1)

Deliverables:

- SQLite graph schema
- entity normalization
- `mentioned_in` edges during `build-graph`
- graph retriever hop-0 only

Success:

```bash
raglab build-graph --index-name default
raglab ask "..." --backend graph --show-sources
```

prints matched entities and directly linked chunks.

### Phase 3b — Co-occurrence graph (Layer 2) — required before benchmark

Deliverables:

- `co_occurs_with` edge builder with guardrails
- 2-hop traversal in graph retriever
- shared scoring module
- `--show-paths` output

Success:

```bash
raglab ask "..." --backend graph --show-paths
```

shows multi-hop paths like:

```text
NSF --co_occurs_with--> "Project Alpha" --mentioned_in--> chunk_42
```

Graph mode retrieves bridge chunks that hop-0 misses on multi-hop questions.

### Phase 3c — Relation edges (Layer 3)

Deliverables:

- GLiNER2 relation extraction per chunk
- `relates_to` edges with typed relations
- relation-aware path scoring

Success:

`--show-paths` shows typed relations on bridge questions; `bridge_hit_rate` improves on relation-heavy failures from 3b.

### Phase 4 — Hybrid RAG

Deliverables:

- vector anchor + graph expansion merge
- deduplication by `chunk_id`
- shared reranking

Success:

```text
hybrid >= vector on multi-hop questions
hybrid >= graph on entity-extraction-mismatch questions
```

### Phase 5 — Evaluation harness

Deliverables:

- `ingest-hotpotqa` command
- automatic scoring (answer + retrieval-depth metrics)
- JSONL results + summary table

Success:

```text
results/vector_hotpotqa_50.jsonl
results/graph_hotpotqa_50.jsonl
results/hybrid_hotpotqa_50.jsonl
```

All three runs use the same `index-name`, chunking, and top-k. Results are directly comparable.

**Do not run the 50-example HotpotQA comparison until Phase 3b is complete.**

### Phase 6 — LangGraph agentic RAG

Deliverables:

- context grader node
- query rewrite node
- retry edge
- answer node

Success:

```text
agentic hybrid improves retrieval misses without increasing hallucination too much
```

---

## 15. Risks and mitigations

| Risk | Mitigation |
|------|------------|
| GLiNER2 misses query entities | fuzzy matching, alias table, hybrid vector fallback |
| Graph-only worse than vector on hop-0 | expected before 3b; co-occurrence + 2-hop is the fix |
| Graph looks weak because relations are missing | ship 3b before benchmark; add 3c for typed bridges |
| Vector/graph index drift | manifest checks; `build-graph` refuses stale corpus |
| OpenRouter free model rate limits | cache generations during eval; start with 20 examples |
| Voyage API cost | embedding cache; batch embeds; lite models first |
| LFM2.5 too small for large context | strict prompts; `--top-k 5`; concise context builder |
| Hub entities pollute traversal | degree cap + hub penalty in scoring |

---

## 16. Post-training

Do not post-train until the harness produces failure examples and you know which failure mode dominates.

Priority order:

```text
retrieval quality > graph traversal depth > context formatting > abstention behavior > post-training
```

If the model fails to follow "answer only from context," fine-tune the Instruct model on grounded QA / abstention / citation behavior. Post-training is out of scope for this MVP because generation goes through OpenRouter.

---

## 17. Dependencies

```toml
[project]
name = "lfm-kg-rag-lab"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
  "typer",
  "rich",
  "python-dotenv",
  "pydantic-settings",
  "openai",
  "voyageai",
  "qdrant-client",
  "networkx",
  "rapidfuzz",
  "datasets",
  "pandas",
  "tqdm",
  "langchain",
  "langchain-community",
  "langchain-text-splitters",
  "gliner2[local]",
]

[project.scripts]
raglab = "raglab.cli:app"
```

---

## 18. Execution sequence

| Step | Work | Gate |
|------|------|------|
| 1 | Repo skeleton, CLI, config, API smoke tests | OpenRouter + Voyage + GLiNER2 respond |
| 2 | Vector index + manifest + embedding cache | `ask --backend vector --show-sources` works |
| 3a | Layer 1 graph (entity → chunk) | graph hop-0 retrieves entity-linked chunks |
| 3b | Layer 2 graph (co-occurrence + 2-hop) | `--show-paths` shows multi-hop traces |
| 4 | Hybrid merge + shared scoring | hybrid beats single-backend on manual spot checks |
| 5 | HotpotQA ingest + eval (20 examples) | inspect failures, tune scoring |
| 5b | HotpotQA eval (50 examples, all backends) | comparable JSONL + summary table |
| 3c | Relation edges (optional, before or after 5b) | typed paths on bridge-question failures |
| 6 | LangGraph agentic flow | retry helps retrieval misses |

---

## 19. Definition of done (MVP)

All of the following must work:

```bash
raglab index-docs --path data/raw --index-name default
raglab build-graph --index-name default
raglab ingest-hotpotqa --split validation --limit 50 --index-name hotpotqa_50
raglab ask "What is this document mainly about?" --backend vector --show-sources
raglab ask "What is this document mainly about?" --backend graph  --show-sources --show-paths
raglab ask "What is this document mainly about?" --backend hybrid --show-sources --show-paths
raglab eval --dataset hotpotqa --backend vector --limit 50 --index-name hotpotqa_50
raglab eval --dataset hotpotqa --backend graph  --limit 50 --index-name hotpotqa_50
raglab eval --dataset hotpotqa --backend hybrid --limit 50 --index-name hotpotqa_50
```

Research MVP is successful when you can produce:

```text
backend   correct   partial   wrong   i_dont_know   recall@k   bridge_hit   avg_hops   avg_latency   avg_context_tokens
vector    ...       ...       ...     ...           ...        ...          ...        ...           ...
graph     ...       ...       ...     ...           ...        ...          ...        ...           ...
hybrid    ...       ...       ...     ...           ...        ...          ...        ...           ...
```

Then you can honestly answer whether graph-based retrieval — with co-occurrence depth and chunk-attached evidence — helped LFM2.5 on real RAG questions.

---

## 20. Source notes

- VoyageAI docs: `input_type="query"` and `input_type="document"`; batch limits; output dimensions; `voyageai.Client.embed()`
- OpenRouter docs: OpenAI-compatible `/api/v1/chat/completions`; model slug `liquid/lfm-2.5-1.2b-instruct:free`
- GLiNER2: local CPU-first extraction; models `fastino/gliner2-base-v1` and `fastino/gliner2-large-v1`; relation extraction API
- Paper under test: ontology/KG RAG works best when chunk text is preserved alongside graph structure; pure entity-relation graphs are too lossy without chunk evidence
