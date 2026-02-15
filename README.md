# 🧠 RAG Knowledge Graph Assistant

A production-ready, multi-agent AI system combining **Retrieval-Augmented Generation (RAG)** with **Knowledge Graphs** for intelligent document analysis and question answering.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-green?logo=fastapi)
![React](https://img.shields.io/badge/React-18+-61DAFB?logo=react)
![Neo4j](https://img.shields.io/badge/Neo4j-5.x-008CC1?logo=neo4j)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 📐 Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     React Frontend                       │
│         (Chat UI · Document Upload · Graph View)         │
└────────────────────────┬────────────────────────────────┘
                         │ REST / SSE Stream
┌────────────────────────▼────────────────────────────────┐
│                  FastAPI Backend                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │          Multi-Agent LangGraph Pipeline           │   │
│  │  [Retriever Agent]→[Reasoning Agent]→[Generator] │   │
│  └───────┬──────────────────────┬───────────────────┘   │
│          │                      │                         │
│  ┌───────▼───────┐    ┌────────▼────────┐               │
│  │ FAISS / Chroma│    │   Neo4j Graph   │               │
│  │  Vector Store │    │  Entity + Rels  │               │
│  └───────────────┘    └─────────────────┘               │
└─────────────────────────────────────────────────────────┘
```

---

## 🚀 Features

- 📄 **Document Ingestion** — Upload PDF, TXT, Markdown, DOCX
- 🔍 **Hybrid Search** — Vector similarity + knowledge graph traversal
- 🕸️ **Knowledge Graph** — LLM-powered entity & relation extraction into Neo4j
- 🤖 **Multi-Agent Pipeline** — Retriever → Reasoner → Generator via LangGraph
- 💬 **Streaming Chat** — Real-time SSE token streaming
- 📊 **Graph Visualizer** — Interactive knowledge graph explorer
- 🌐 **5 Use-Case Modes** — Enterprise, Cloud, Incident, Policy, Research
- 🐳 **Docker-First** — One command to run everything

---

## 🌍 Use Cases

| Mode | Input | Output |
|------|-------|--------|
| 🏢 Enterprise Knowledge | Internal docs, policies | Structured Q&A |
| ☁️ Cloud Advisor | AWS/GCP/Azure docs | Architecture + cost recommendations |
| 🛡️ Incident Analyzer | Logs, runbooks | Root cause + postmortem |
| ⚖️ Policy Analyzer | Regulations, compliance | Contradictions & gaps |
| 🧬 Research Synthesizer | Academic papers | Methodology comparison |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI + Python 3.11+ |
| LLM | OpenAI GPT-4o-mini / Ollama (local) |
| Embeddings | OpenAI / HuggingFace sentence-transformers |
| Vector DB | ChromaDB (default) / FAISS |
| Knowledge Graph | Neo4j 5.x |
| Agent Framework | LangGraph |
| Frontend | React 18 + Tailwind CSS |
| Infra | Docker Compose |

---

## 📦 Quick Start

### Prerequisites
- Python 3.11+, Node.js 18+, Docker & Docker Compose
- OpenAI API key (or Ollama for local LLMs)

### 1. Clone & configure

```bash
git clone https://github.com/YOUR_USERNAME/rag-kg-assistant.git
cd rag-kg-assistant
cp .env.example .env
# Edit .env — add your OPENAI_API_KEY
```

### 2. Start with Docker (recommended)

```bash
docker-compose up -d
```

Services started:
- Frontend → http://localhost:3000
- Backend API → http://localhost:8000  (Swagger: /docs)
- Neo4j Browser → http://localhost:7474
- ChromaDB → http://localhost:8001

### 3. Local development

```bash
# Run setup script
chmod +x scripts/setup.sh && ./scripts/setup.sh

# Start Neo4j + ChromaDB via Docker
docker-compose up -d neo4j chromadb

# Backend (terminal 1)
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Frontend (terminal 2)
cd frontend
npm install && npm run dev
```

### 4. Load sample data

```bash
python scripts/ingest_sample_data.py
```

---

## 📁 Project Structure

```
rag-kg-assistant/
├── backend/
│   ├── main.py                    # FastAPI entry point
│   ├── config.py                  # Settings (pydantic-settings)
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── agents/
│   │   ├── orchestrator.py        # LangGraph multi-agent pipeline
│   │   ├── retriever_agent.py     # Hybrid RAG retrieval
│   │   ├── reasoning_agent.py     # Chain-of-thought analysis
│   │   └── generator_agent.py     # Answer synthesis
│   ├── rag/
│   │   ├── embeddings.py          # OpenAI / HuggingFace embeddings
│   │   ├── vector_store.py        # FAISS / ChromaDB wrapper
│   │   ├── retriever.py           # Hybrid retriever
│   │   └── ingestion.py           # Document loading & chunking
│   ├── knowledge_graph/
│   │   ├── neo4j_client.py        # Async Neo4j driver wrapper
│   │   ├── entity_extractor.py    # LLM entity/relation extraction
│   │   └── graph_builder.py       # Graph construction pipeline
│   ├── llm/
│   │   └── client.py              # OpenAI + Ollama abstraction
│   ├── api/routes/
│   │   ├── query.py               # POST /query, POST /query/stream
│   │   ├── documents.py           # POST /documents/upload
│   │   └── graph.py               # GET /graph/data, /entities, /stats
│   └── utils/
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── components/
│   │   │   ├── ChatInterface.jsx
│   │   │   ├── DocumentUpload.jsx
│   │   │   ├── GraphViewer.jsx
│   │   │   └── UseCaseSelector.jsx
│   │   ├── hooks/useChat.js
│   │   └── utils/api.js
│   ├── package.json
│   ├── vite.config.js
│   └── Dockerfile
├── scripts/
│   ├── setup.sh                   # One-time dev setup
│   └── ingest_sample_data.py      # Load demo content
├── tests/
│   └── backend/
│       ├── test_api.py
│       └── test_entity_extractor.py
├── docs/architecture.md
├── docker-compose.yml
├── pytest.ini
├── .env.example
└── .gitignore
```

---

## 🔌 API Reference

### Query
```http
POST /api/query
{"query": "What is GDPR?", "use_case": "policy", "top_k": 5, "use_graph": true}
```

### Stream query (SSE)
```http
POST /api/query/stream
# Returns: status → reasoning → token… → done events
```

### Upload document
```http
POST /api/documents/upload
form-data: file=<file>, use_case="policy", build_graph=true
```

### Graph data
```http
GET /api/graph/data?use_case=policy&limit=100
GET /api/graph/entities?query=GDPR
GET /api/graph/stats
```

Full docs at `http://localhost:8000/docs`

---

## ⚙️ Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key | required |
| `LLM_PROVIDER` | `openai` or `ollama` | `openai` |
| `OPENAI_MODEL` | Model name | `gpt-4o-mini` |
| `VECTOR_STORE` | `chroma` or `faiss` | `chroma` |
| `NEO4J_URI` | Neo4j bolt URI | `bolt://localhost:7687` |
| `NEO4J_PASSWORD` | Neo4j password | `password` |
| `EMBEDDING_MODEL` | Embedding model | `text-embedding-3-small` |

See `.env.example` for the full list.

---

## 🤝 Contributing

1. Fork → `git checkout -b feature/my-feature`
2. Commit → `git commit -m 'Add my feature'`
3. Push → `git push origin feature/my-feature`
4. Open a Pull Request

---

## 📄 License

MIT — see [LICENSE](LICENSE)
