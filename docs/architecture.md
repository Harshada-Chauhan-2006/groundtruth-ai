# Architecture (matches the code)

## Components and data flow
```mermaid
flowchart LR
  UI[Streamlit] --> API[FastAPI]
  API --> P[PDF processor] --> J[(JSON and PDFs)]
  J --> C[Chunker] --> E[Embedder] --> V[(FAISS)]
  API --> R[Retrieval: dense, BM25, rerank] --> V
  R --> L[Ollama LLM]
  API --> Q[(SQLite)]
  J -. optional PDF copy .-> S3[(AWS S3)]
```

## Question sequence
```mermaid
sequenceDiagram
  User->>UI: question
  UI->>API: POST /ask
  API->>Retrieval: search
  Retrieval-->>API: passages
  API->>LLM: passages and question
  LLM-->>API: answer
  API-->>UI: answer, citations, passages
```

## Use cases
```mermaid
flowchart LR
  U((User)) --> A(Manage documents)
  U --> B(Ask questions)
  U --> C(Inspect retrieval)
  U --> D(Label and evaluate)
```

## Database
- documents(id, name, size, uploaded_at, status, pages)
- queries(created_at, seconds)
- runs(id, created_at, config, results)
