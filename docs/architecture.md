# Architecture Deep-Dive

## Multi-Agent Pipeline

```
User Query
    │
    ▼
┌─────────────────────────────────────────┐
│          Retriever Agent                │
│  • Embeds query via OpenAI/HuggingFace  │
│  • Parallel vector + graph search       │
│  • Deduplicates and ranks results       │
└──────────────┬──────────────────────────┘
               │  retrieved_docs: List[Dict]
               ▼
┌─────────────────────────────────────────┐
│          Reasoning Agent               │
│  • Use-case-specific system prompt     │
│  • Chain-of-thought JSON response      │
│  • Outputs key_insights + confidence   │
└──────────────┬──────────────────────────┘
               │  reasoning + insights
               ▼
┌─────────────────────────────────────────┐
│          Generator Agent               │
│  • Synthesises final answer            │
│  • Streams tokens via SSE              │
│  • Includes source attribution         │
└─────────────────────────────────────────┘
```

## Hybrid Retrieval

The retriever combines two signals:

1. **Vector similarity** (weight: alpha, default 0.7)
   - Embeds query → cosine similarity over document chunks
   - Returns semantically similar passages

2. **Knowledge graph traversal** (weight: 1-alpha, default 0.3)
   - Keyword match on entity names/descriptions in Neo4j
   - Converts entity records to `Document` objects

Results are deduplicated by content hash before being passed downstream.

## Knowledge Graph Construction

On document upload (when `build_graph=true`):

```
Document chunks
    │
    ▼ (concurrent, 3 chunks at a time)
LLM entity extraction  ──→  {"entities": [...], "relationships": [...]}
    │
    ▼
Neo4j MERGE (idempotent — re-uploading is safe)
  - Entity nodes with name, type, description, source, use_case
  - RELATES_TO edges with type and weight
```

## Streaming (SSE)

The `/api/query/stream` endpoint emits these events in order:

```
data: {"type": "status",    "message": "Searching knowledge base..."}
data: {"type": "status",    "message": "Found N documents. Analysing..."}
data: {"type": "reasoning", "insights": [...], "confidence": 0.85}
data: {"type": "status",    "message": "Generating answer..."}
data: {"type": "token",     "content": "The "}
data: {"type": "token",     "content": "answer "}
...
data: {"type": "done",      "sources": [...], "confidence": 0.85}
```

The frontend `useChat` hook consumes these events to progressively render:
- Status indicators
- Reasoning/insight panel
- Streamed answer tokens

## Graceful Degradation

| Service Down | Behaviour |
|---|---|
| Neo4j | Graph retrieval skipped; vector-only mode |
| ChromaDB | Ingestion fails with 500; chat unavailable |
| OpenAI | Error propagated to client with message |
| Ollama | Falls back if provider set to openai |

## API Route Map

```
POST   /api/query                         → run_pipeline()
POST   /api/query/stream                  → SSE streaming
POST   /api/documents/upload              → ingest_file()
POST   /api/documents/upload-batch        → multiple ingest_file()
GET    /api/documents/supported-types     → static list
GET    /api/graph/data                    → Neo4j nodes + edges
GET    /api/graph/entities                → entity search
GET    /api/graph/entities/{name}/neighbors → hop traversal
GET    /api/graph/stats                   → counts
GET    /health                            → {"status": "ok"}
GET    /docs                              → Swagger UI
```
