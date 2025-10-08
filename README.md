# MCP Graph-RAG — Multi-Agent MCP Stack for Regulatory & Contract Analysis

<p align="center">
  <img src="assets/logo-mcp-graph-rag.svg" alt="mcp Graph-RAG" width="280"/>
</p>

> **Goal**
> A **scalable, maintainable** solution for **hybrid GRAPH-RAG** over regulatory corpora (DL/DM, decrees, laws) and contracts.
> It combines **vector search** and a **knowledge graph**, exposed through minimal **MCP servers** (**Knowledge**, **Writer**, **Review**) orchestrated by a thin **Orchestrator** and served by a **Web BFF/UI**.
> Designed for **traceability (citations/“as-of” anchors)**, **governance/HITL**, and **end-to-end audit**.
> Reference storage: **Neo4j** (KG), **Qdrant** (embeddings/chunks), **MinIO/S3** (artifacts/originals), **SQL** (audit).

---

## Introduction

This platform is built to provide **verifiable answers** to questions about **regulations** and **amendments** that impact **company contracts**. The problem isn’t just “find the right paragraph,” but to **understand what is in force as of a requested date**, how versions have **changed over time**, and where those changes **impact** contract clauses. That’s why we adopt a **Graph-RAG** approach: we pair semantic retrieval with a **knowledge graph** that models **relationships** (CITA, MODIFICA, ABROGA, IMPATTA_SU) and **temporal validity**.

The user interacts with a **minimal UI**: a chatbot with clickable citations and two operational views (a **grid** to explore amendments; a **detail view** that shows **redlines** and **consolidated text**). Under the hood, three focused, stateless **MCP** services: **Knowledge** (read/search/graph expansion), **Writer** (redline, consolidation, export), **Review** (policy, HITL, audit). A thin **Orchestrator** composes capabilities into deterministic paths; a **BFF** exposes a unified API to the UI.

---

## Architecture at a glance

```mermaid
flowchart LR
  classDef store fill:#eef2ff,stroke:#4338ca,rx:8,ry:8

  UI[Web UI]
  BFF[API Gateway / Web BFF]
  ORCH[Orchestrator]

  subgraph MCP [MCP servers]
    K[Knowledge<br>Hybrid Retrieval + Graph RO]
    W[Writer<br>Summary + Redline + Consolidation]
    R[Review<br>Governance + HITL + Audit]
  end

  VDB[Vector DB Qdrant]:::store
  KG[Graph DB Neo4j]:::store
  OBJ[Object Storage MinIO/S3]:::store
  SQL[SQL Audit]:::store

  UI --> BFF
  BFF --> ORCH

  ORCH --> K
  ORCH --> W
  ORCH --> R

  K <--> VDB
  K <--> KG
  W <--> OBJ
  R --> SQL
```

Locally the stack can be started with **Docker Compose** and includes health checks, MinIO bucket initialization, and an **ingestion** job. In production we recommend Kubernetes: **Neo4j** in a StatefulSet with persistent volumes; **Bolt** (7687) private; **HTTP** (7474) exposed only if necessary.

---

## Multi-agent MCP system, in practice

### Why multi-agent

* **Separation of concerns**: retrieval/graph, redline/consolidation, governance/HITL have different lifecycles and load profiles.
* **Evolvability**: each service scales, updates, and versions independently.
* **Traceability**: clear boundaries = readable logs and metrics (who decided what, with which sources, and when).

### Essential roles

| Agent     | What it does                               | Main endpoints                                                          | I/O                    |
| --------- | ------------------------------------------ | ----------------------------------------------------------------------- | ---------------------- |
| Knowledge | Hybrid retrieval, graph expansion, lineage | `/search_hybrid`, `/expand_graph`, `/get_lineage`                       | **Reads** Qdrant/Neo4j |
| Writer    | Draft answer, **redline**, export          | `/draft_answer`, `/make_redline`, `/render`                             | **Reads/Writes** MinIO |
| Review    | Policy, citations, **HITL**, and audit     | `/validate_policy`, `/open_review`, `/commit_decision`, `/log_feedback` | **Writes** SQL (audit) |

> **Note**: for an MVP, **Knowledge** is sufficient; **Writer** and **Review** are activated when you need **redlines** and **governance**.

### I/O contracts between agents

* **context_bundle** (K → W):
  `{"chunks":[], "anchors":[], "subgraph":{"nodes":[],"edges":[]}, "lineage":{}, "as_of_date":"YYYY-MM-DD"}`
* **answer_package** (W → R):
  `{"answer_html":"...", "citations":[{"anchor":"art3","url":"..."}], "artifacts":["s3://.../redline.html"], "prompt_hash":"...", "model_version":"...", "anchors":[...]}`
* All payloads are **typed** (see `libs/common/schemas.py`) and **idempotent** (content-hash where appropriate).

### Orchestration and CrewAI

* The **Orchestrator** executes a **deterministic flow**: `Knowledge → Writer → Review` (or just `Knowledge` for Q&A).
* Optional **CrewAI** to model the team:

  * `KnowledgeAgent` uses Knowledge MCP tools;
  * `WriterAgent` uses Writer;
  * `ReviewAgent` uses Review;
  * **Simple sequencing** = predictability, testability, localized retries.

### Typical end-to-end sequence

```mermaid
sequenceDiagram
  participant UI
  participant BFF
  participant ORCH
  participant K as Knowledge MCP
  participant W as Writer MCP
  participant R as Review MCP

  UI->>BFF: POST /chat {query, as_of}
  BFF->>ORCH: /chat
  ORCH->>K: /search_hybrid
  K-->>ORCH: chunks + anchors
  ORCH->>K: /expand_graph {anchors, as_of}
  K-->>ORCH: nodes + edges + lineage
  ORCH->>W: /draft_answer {context_bundle}
  W-->>ORCH: answer_html + citations
  ORCH->>W: /make_redline {base, amend}
  W-->>ORCH: artifacts [html/pdf]
  ORCH->>R: /validate_policy {answer_package}
  R-->>ORCH: decision + audit_id
  ORCH-->>BFF: stream {answer, citations, audit_id}
  BFF-->>UI: render answer + redline link
```

### Resilience and failures

* **Timeouts and retries** per call; **circuit breaker** towards each MCP.
* **Graceful degradation**: if W or R are unavailable → the system still serves Q&A from **Knowledge** with citations.
* **Request-id/Trace-id** consistent end-to-end for audit.

### Security

* **API-Key/JWT** for **Writer** and **Review** (sensitive operations).
* **Allowlist** IPs for **Knowledge**; **restrictive CORS** at the BFF.
* **mTLS/NetworkPolicy** optional in enterprise environments.

### Scalability

* **Knowledge** scales **horizontally**; query caching and Qdrant index pre-warm.
* **Writer** scales on redline/export load; **Review** scales with HITL task volume.
* **Decoupling**: if needed, queues/event bus between ORCH↔W↔R (for massive redline batches).

---

## Graph data model

```mermaid
erDiagram
  NORMA_DOCUMENTO {
    string node_id PK
    string titolo
    date   date_effective
  }
  ARTICOLO {
    string node_id PK
    string numero
    date   date_effective
  }
  COMMA {
    string node_id PK
    string numero
    date   date_effective
  }
  CONTRATTO_DOCUMENTO {
    string node_id PK
    string titolo
    date   date_effective
  }
  CLAUSOLA {
    string node_id PK
    string codice
    date   date_effective
  }

  NORMA_DOCUMENTO ||--o{ ARTICOLO : CONTIENE
  ARTICOLO ||--o{ COMMA : CONTIENE
  CONTRATTO_DOCUMENTO ||--o{ CLAUSOLA : CONTIENE

  ARTICOLO ||--|| ARTICOLO : MODIFICA
  ARTICOLO ||--|| ARTICOLO : ABROGA
  ARTICOLO ||--o{ NORMA_DOCUMENTO : CITA
  COMMA ||--o{ CLAUSOLA : IMPATTA_SU
  ARTICOLO ||--|| ARTICOLO : VERSION_OF
```

Edges **MODIFICA**, **ABROGA**, **VERSION_OF** carry `valid_from`/`valid_to`; nodes carry `date_effective` → reliable **as-of** queries and lineage.

---

## Ingestion pipeline

```mermaid
flowchart LR
  SRC["Sources datasets/sample_docs, upload via BFF\nPDF · DOCX · TXT"] -->|read_bytes| ING["Ingestion Worker\napps/ingestion/run_once.py"]

  subgraph PIPE[Ingestion Pipeline]
    P["Parsing\npdfminer.six, python-docx"] --> C["Chunking\nArticle/Paragraph → semantic fallback"]
    C --> NER["NER/RE\nCITA · MODIFICA · ABROGA · IMPATTA_SU"]
    NER --> PER["Persistence build payloads"]
  end

  ING -->|parse_document| P

  subgraph INFRA[Infra / Data Layer]
    OBJ["MinIO S3\nuploads, artifacts"]
    VDB["Qdrant\ncollection: chunks"]
    KG["Neo4j\nlabels/rels with temporal attributes"]
    SQL["SQL Audit"]
  end

  PER -->|put_object originals| OBJ
  PER -->|upsert_embeddings chunks| VDB
  PER -->|upsert_nodes_edges nodes/edges| KG

  KTOOLS["Knowledge ingest tools"] -. optional .-> PER
```

Key components: `apps/ingestion/{parsing,chunking,ner_re}.py` and clients `libs/clients/*`. Config in `configs/*.yaml` + `configs/app.env`.

---

## Hybrid search, “as-of”, and lineage

**Knowledge** combines lexical and vector scores: `score = α·bm25 + (1−α)·vector` with light reranking.
**As-of** filters are applied on nodes/edges (dates and validity); **graph expansion** over anchors (e.g., `art3.c2`) includes relevant **MODIFICA/ABROGA** edges. **Lineage** maps ids → applicable version.

Example `/search_hybrid`:

```json
{"query":"obblighi dell'Operatore e trasparenza","as_of":"2024-07-01","k":15}
```

Example `/expand_graph`:

```json
{"anchors":["art3"],"as_of_date":"2024-07-01","hops":2}
```

---

## Amendments, redlines, and consolidated text

The **grid** (Template 1) filters by **as-of**; the **detail** (Template 2) shows **HTML redlines** with insertions and deletions, exportable to **PDF/HTML** on MinIO with presigned URLs. The **consolidated** text applies MODIFICA/ABROGA patches in temporal order while preserving **lineage**.

---

## UI and BFF

React/Vite UI with **streaming** chat, global **as-of** selector and templates. The BFF handles **/chat**, **/upload**, CORS, logging, timeouts; the Orchestrator composes MCP services into deterministic pipelines.

---

## Local run

```bash
cd infra/docker
docker compose up -d --build
# then:
python apps/ingestion/run_once.py
```

Ports: UI `:5173`, BFF `:8020`, ORCH `:8010`, K `:8001`, W `:8002`, R `:8003`, Neo4j `:7474`, Qdrant `:6333`, MinIO `:9001`.

---

## Essential configuration

```dotenv
NEO4J_PASSWORD=neo4j_pass_change_me
QDRANT_URL=http://qdrant:6333
S3_ENDPOINT=http://minio:9000
S3_ACCESS_KEY=miniokey
S3_SECRET_KEY=miniostrongsecret
S3_BUCKET_ARTIFACTS=artifacts
S3_BUCKET_UPLOADS=uploads
KNOWLEDGE_URL=http://mcp-knowledge:8001
WRITER_URL=http://mcp-writer:8002
REVIEW_URL=http://mcp-review:8003
ORCHESTRATOR_URL=http://orchestrator:8010
BFF_URL=http://web-bff:8020
```

---

## Deploying Neo4j on AWS/Azure

We recommend **Kubernetes** (EKS/AKS) with StatefulSet and persistent volumes; keep **Bolt** private. Backups with `neo4j-admin database dump` to S3/Blob; documented restore. Alternatives (ECS Fargate/EFS, Azure Container Apps) for dev/stage.

---

## Observability and security

**JSON** logs with end-to-end **request-id**; **OpenTelemetry** tracing; Prometheus/Grafana metrics. **CORS** at the BFF, **API-Key/JWT** for MCP services, **K8s/Vault Secrets**; **mTLS/NetworkPolicy** where required. Policy Review: PII and minimum citation thresholds.

---

## Testing, evaluation, and quality

Sample data, **ingestion seed**, and **integration suite** cover ingestion → retrieval → redline → policy → review. RAG eval (optional Ragas/TruLens) powers a **CI gate**. Extended graph checks with **SHACL** and controls on **temporal overlaps**, **orphan citations**, **cardinalities**.

---

## Future work

More sophisticated rerankers, consolidation with **structural patches**, richer **SHACL**, enterprise **OIDC/mTLS**, and full **CI/CD** (build/push images, e2e Compose, automated Helm upgrades). These do not change the architecture: they plug into the typed contracts.


