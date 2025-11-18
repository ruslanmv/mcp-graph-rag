# MCP Graph-RAG

<p align="center">
  <img src="assets/logo-mcp-graph-rag.svg" alt="MCP Graph-RAG" width="280"/>
</p>

<p align="center">
  <strong>Multi-Agent MCP Stack for Regulatory & Contract Analysis with Graph-RAG</strong>
</p>

<p align="center">
  <a href="#features">Features</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#installation">Installation</a> •
  <a href="#usage">Usage</a> •
  <a href="#documentation">Documentation</a> •
  <a href="#contributing">Contributing</a> •
  <a href="#license">License</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-blue.svg" alt="Python Version">
  <img src="https://img.shields.io/badge/license-Apache%202.0-green.svg" alt="License">
  <img src="https://img.shields.io/badge/code%20style-ruff-000000.svg" alt="Code Style">
  <img src="https://img.shields.io/badge/PRs-welcome-brightgreen.svg" alt="PRs Welcome">
</p>

---

## 📋 Table of Contents

- [About](#about)
- [Features](#features)
- [Architecture](#architecture)
- [Installation](#installation)
- [Usage](#usage)
- [Configuration](#configuration)
- [Development](#development)
- [Testing](#testing)
- [Deployment](#deployment)
- [Documentation](#documentation)
- [Contributing](#contributing)
- [License](#license)
- [Author](#author)
- [Acknowledgments](#acknowledgments)

---

## 🎯 About

**MCP Graph-RAG** is a production-ready, scalable solution for **hybrid Graph-RAG** (Retrieval-Augmented Generation) over regulatory corpora, legal documents, and contracts. It combines **vector search** with a **knowledge graph** to provide verifiable, traceable answers with full audit capability.

### Problem Statement

Organizations dealing with regulatory compliance and contract management face challenges:

- **Finding relevant information** across thousands of legal documents
- **Understanding temporal validity** - what was in force on a specific date
- **Tracking amendments and changes** over time
- **Impact analysis** - how regulations affect existing contracts
- **Governance and audit trails** for compliance

### Solution

MCP Graph-RAG addresses these challenges through:

- **Hybrid retrieval**: Combining semantic vector search (Qdrant) with graph traversal (Neo4j)
- **Temporal awareness**: Tracking validity periods and historical changes
- **Multi-agent architecture**: Specialized MCP servers for knowledge, writing, and review
- **Full traceability**: Citation tracking, audit logs, and human-in-the-loop (HITL) workflow
- **Production-ready infrastructure**: Docker, Kubernetes, observability, and CI/CD

---

## ✨ Features

### Core Capabilities

- 🔍 **Hybrid Search**: Combines BM25 lexical search with semantic vector embeddings
- 🕸️ **Knowledge Graph**: Models relationships (CITA, MODIFICA, ABROGA, IMPATTA_SU) between legal entities
- 📅 **Temporal Queries**: "As-of" date filtering for historical accuracy
- 📝 **Redline Generation**: Visual diff of document changes over time
- ✅ **Policy Validation**: Automated checks for PII, citations, and compliance
- 👤 **Human-in-the-Loop**: Review workflow for sensitive decisions
- 🔐 **Full Audit Trail**: Complete logging of all operations

### Technical Features

- **Multi-Agent MCP Architecture**: Separation of concerns (Knowledge, Writer, Review)
- **Type-Safe Contracts**: Pydantic models for all data structures
- **Retry & Circuit Breakers**: Resilient service communication
- **Streaming Responses**: Real-time answer generation
- **Observability**: Structured logging, OpenTelemetry tracing, Prometheus metrics
- **Container-Ready**: Docker Compose for local dev, Kubernetes/Helm for production
- **Comprehensive Testing**: Unit, integration, E2E, and performance tests

---

## 🏗️ Architecture

### System Overview

```mermaid
flowchart LR
  classDef store fill:#eef2ff,stroke:#4338ca,rx:8,ry:8

  UI[Web UI<br/>React/Vite]
  BFF[API Gateway<br/>Web BFF]
  ORCH[Orchestrator<br/>Flow Coordination]

  subgraph MCP [MCP Servers]
    K[Knowledge<br/>Hybrid Retrieval + Graph]
    W[Writer<br/>Redline + Export]
    R[Review<br/>Governance + HITL]
  end

  VDB[Vector DB<br/>Qdrant]:::store
  KG[Graph DB<br/>Neo4j]:::store
  OBJ[Object Storage<br/>MinIO/S3]:::store
  SQL[SQL Audit<br/>PostgreSQL]:::store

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

### Multi-Agent MCP Design

| Agent | Purpose | Main Endpoints | Storage |
|-------|---------|----------------|---------|
| **Knowledge** | Hybrid retrieval, graph expansion, lineage tracking | `/search_hybrid`<br/>`/expand_graph`<br/>`/get_lineage` | **Reads**: Qdrant, Neo4j |
| **Writer** | Draft answers, generate redlines, export documents | `/draft_answer`<br/>`/make_redline`<br/>`/render` | **Reads/Writes**: MinIO/S3 |
| **Review** | Policy validation, HITL workflow, audit logging | `/validate_policy`<br/>`/open_review`<br/>`/commit_decision` | **Writes**: PostgreSQL |

### Data Model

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

---

## 🚀 Installation

### Prerequisites

- **Python**: 3.11 or higher
- **uv**: Fast Python package installer ([Install](https://github.com/astral-sh/uv))
- **Docker**: 24.0+ and Docker Compose 2.0+
- **Make**: Build automation tool

### Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/ruslanmv/mcp-graph-rag.git
cd mcp-graph-rag

# 2. Install dependencies using uv
make install

# 3. Start all services with Docker Compose
make up

# 4. Run ingestion pipeline (seed demo data)
make ingest
```

### Installation Options

#### Development Environment

```bash
# Install with all dev dependencies
make install-dev

# Setup pre-commit hooks
make pre-commit-install

# Complete setup (install + pre-commit)
make setup
```

#### Production Environment

```bash
# Install production dependencies only
make install-prod
```

#### Manual Installation

If you prefer not to use `make`:

```bash
# Using uv (recommended)
uv sync --all-extras

# Using pip
pip install -e ".[dev]"
```

---

## 📖 Usage

### Local Development

#### Start All Services

```bash
make up
```

**Access Points:**
- UI: http://localhost:5173
- BFF: http://localhost:8020
- Orchestrator: http://localhost:8010
- Knowledge MCP: http://localhost:8001
- Writer MCP: http://localhost:8002
- Review MCP: http://localhost:8003
- Neo4j Browser: http://localhost:7474
- Qdrant UI: http://localhost:6333/dashboard
- MinIO Console: http://localhost:9001

#### Run Ingestion

```bash
# Ingest sample documents
make ingest

# Or seed demo data
make seed-demo
```

#### Query the System

```bash
# Example: Hybrid search
curl -X POST http://localhost:8001/search_hybrid \
  -H "Content-Type: application/json" \
  -d '{
    "query": "obblighi dell'\''Operatore e trasparenza",
    "as_of": "2024-07-01",
    "k": 15
  }'

# Example: Graph expansion
curl -X POST http://localhost:8001/expand_graph \
  -H "Content-Type: application/json" \
  -d '{
    "anchors": ["art3"],
    "as_of_date": "2024-07-01",
    "hops": 2
  }'
```

### End-to-End Workflow

```mermaid
sequenceDiagram
  participant UI
  participant BFF
  participant ORCH as Orchestrator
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

---

## ⚙️ Configuration

### Environment Variables

Key configuration in `configs/app.env`:

```bash
# Neo4j Configuration
NEO4J_URI=bolt://neo4j:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_secure_password

# Qdrant Configuration
QDRANT_URL=http://qdrant:6333

# MinIO/S3 Configuration
S3_ENDPOINT=http://minio:9000
S3_ACCESS_KEY=your_access_key
S3_SECRET_KEY=your_secret_key
S3_BUCKET_ARTIFACTS=artifacts
S3_BUCKET_UPLOADS=uploads

# Service URLs
KNOWLEDGE_URL=http://mcp-knowledge:8001
WRITER_URL=http://mcp-writer:8002
REVIEW_URL=http://mcp-review:8003
ORCHESTRATOR_URL=http://orchestrator:8010
BFF_URL=http://web-bff:8020
```

### Configuration Files

- `configs/graphdb.yaml` - Neo4j settings
- `configs/vectordb.yaml` - Qdrant settings
- `configs/security.yaml` - Security policies
- `configs/policies/review_rules.json` - Review policy rules

---

## 🛠️ Development

### Code Quality

```bash
# Format code
make format

# Run linters
make lint

# Auto-fix linting issues
make lint-fix

# Type checking
make type

# Run all quality checks
make check
```

### Testing

```bash
# Run all tests
make test

# Unit tests only
make test-unit

# Integration tests
make test-integration

# End-to-end tests
make test-e2e

# Performance tests
make test-performance

# Tests with coverage
make test-cov
```

### RAG Evaluation

```bash
# Run RAG evaluation with CI gates
make eval

# Run RAGAS evaluation
make eval-ragas
```

### Development Tools

```bash
# Start Python shell
make shell

# Start Jupyter notebook
make notebook

# Watch for changes and run tests
make watch
```

---

## 🧪 Testing

### Test Structure

```
tests/
├── unit/              # Unit tests for individual components
├── integration/       # Integration tests for service interactions
├── performance/       # Performance benchmarks
└── regression/        # Regression test suite
```

### Running Tests

```bash
# All tests
make test

# Specific test markers
pytest -m unit
pytest -m integration
pytest -m e2e
pytest -m slow
```

### Test Coverage

```bash
# Generate coverage report
make test-cov

# View HTML report
open htmlcov/index.html
```

---

## 🚢 Deployment

### Docker Compose (Local/Dev)

```bash
# Start services
make up

# Stop services
make down

# Restart services
make restart

# View logs
make logs

# Clean up
make clean-docker
```

### Kubernetes (Production)

#### Using kubectl

```bash
# Deploy to Kubernetes
make k8s-deploy

# Check status
make k8s-status
```

#### Using Helm

```bash
# Install Helm chart
make helm-install

# Upgrade Helm chart
make helm-upgrade

# Uninstall
make helm-uninstall
```

### CI/CD Pipeline

```bash
# Run all CI checks
make ci-check

# Run quality gates
make gates

# Build and push images
make build-and-push
```

---

## 📚 Documentation

### Additional Documentation

- [Validation & Evals](docs/validation-evals.md) - RAG evaluation strategy
- [Review & HITL](docs/review-hitl.md) - Human-in-the-loop workflow
- [UI/BFF Implementation](docs/ui-bff-implementation.md) - Frontend architecture
- [Production Deployment](docs/production-docker-compose.md) - Production deployment guide

### API Documentation

Once services are running:

- Knowledge MCP: http://localhost:8001/docs
- Writer MCP: http://localhost:8002/docs
- Review MCP: http://localhost:8003/docs
- Orchestrator: http://localhost:8010/docs
- BFF: http://localhost:8020/docs

### Generate Documentation

```bash
# Serve documentation locally
make docs-serve

# Build documentation
make docs-build

# Deploy to GitHub Pages
make docs-deploy
```

---

## 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

### Development Workflow

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Install dev dependencies**: `make install-dev`
4. **Make your changes** with proper:
   - Docstrings (Google style)
   - Type hints
   - Unit tests
   - Integration tests (if applicable)
5. **Run quality checks**: `make check`
6. **Run tests**: `make test`
7. **Commit your changes**: `git commit -m 'Add amazing feature'`
8. **Push to the branch**: `git push origin feature/amazing-feature`
9. **Open a Pull Request**

### Code Standards

- **PEP 8**: Follow Python style guide
- **Type Hints**: All functions must have type annotations
- **Docstrings**: Google-style docstrings for all public APIs
- **Test Coverage**: Minimum 70% coverage required
- **Linting**: Code must pass `ruff` and `mypy` checks

### Pre-commit Hooks

```bash
# Install pre-commit hooks
make pre-commit-install

# Run pre-commit manually
pre-commit run --all-files
```

---

## 📄 License

This project is licensed under the **Apache License 2.0** - see the [LICENSE](LICENSE) file for details.

```
Copyright 2025 Ruslan Magana

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
```

---

## 👤 Author

**Ruslan Magana**

- Website: [https://ruslanmv.com](https://ruslanmv.com)
- GitHub: [@ruslanmv](https://github.com/ruslanmv)
- LinkedIn: [ruslanmv](https://www.linkedin.com/in/ruslanmv/)

---

## 🙏 Acknowledgments

- **FastAPI**: Modern, fast web framework for building APIs
- **Neo4j**: Leading graph database platform
- **Qdrant**: High-performance vector database
- **Sentence Transformers**: State-of-the-art sentence embeddings
- **CrewAI**: Multi-agent orchestration framework
- **Astral (uv)**: Lightning-fast Python package installer

---

## 📊 Project Status

- ✅ Core architecture implemented
- ✅ Knowledge MCP service
- ✅ Writer MCP service
- ✅ Review MCP service
- ✅ Orchestrator
- ✅ Web BFF & UI
- ✅ Docker Compose setup
- ✅ Kubernetes manifests
- ✅ Observability stack
- ✅ Testing framework
- ⏳ Production LLM integration
- ⏳ Advanced redline logic
- ⏳ Complete SQL audit implementation

---

## 🗺️ Roadmap

### Q1 2025
- [ ] Production LLM integration (OpenAI, Anthropic, local models)
- [ ] Advanced redline with structural patches
- [ ] Complete SQL audit trail implementation
- [ ] SHACL ontology validation

### Q2 2025
- [ ] Enterprise OIDC/mTLS support
- [ ] Advanced reranking models
- [ ] GraphQL API layer
- [ ] Multi-tenant support

### Q3 2025
- [ ] Real-time collaboration features
- [ ] Advanced analytics dashboard
- [ ] ML-based anomaly detection
- [ ] Automated compliance reporting

---

<p align="center">
  Made with ❤️ by <a href="https://ruslanmv.com">Ruslan Magana</a>
</p>

<p align="center">
  <a href="#-table-of-contents">Back to Top ↑</a>
</p>
