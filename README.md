# VisArt — Constraint-Guided Visual Analytics

VisArt is a Multi-Agent architecture for generating complex D3.js data visualizations guided by rigorous academic design constraints. It has been recently refactored into a full Monorepo featuring a distinct Backend (FastAPI + Agentic Engine + FAISS) and Frontend (React Thin Client).

---

## 🏗️ Architecture

- **`frontend/`**: Contains the React application powered by Vite. It serves as purely a display and data ingestion layer. All logic interactions pipe out to the Backend AI engine via REST API.
- **`backend/`**: Contains the core Python Multi-Agent Logic.
  - **`api/`**: FastAPI routers (`main.py`).
  - **`core/`**: Configuration, LLM Factories (routing models), and multi-turn Memory Managers.
  - **`rag/`**: FAISS vector database integration for semantic rule-matching.
  - **`agents/`**: HelloAgents-inspired ReAct logic classes (`Generator` and `Critic`).
  - **`mcp/`**: Standard Model Context Protocol classes representing plugins to the Agent.
- **`data/`**: Text-based ground truths (`.jsonl`) that the RAG engine ingests.

---

## 🚀 Getting Started

### 1. Setup Data Indexing (One-Time)
Before running the backend, you must generate the semantic search index mapping the raw `.jsonl` files to high-performance FAISS embeddings.
```bash
cd backend/rag
python migrate_faiss.py
```

### 2. Start the Backend API
The backend requires a configured `.env` with variables like `LLM_PROVIDER_MODEL` (e.g. `gemini/gemini-1.5-flash`), `LLM_API_KEY`, etc.
```bash
cd backend
python -m uvicorn api.main:app --reload
```
*The server will boot on `http://localhost:8000`.*

### 3. Start the Frontend Application
In a separate terminal, start the UI.
```bash
cd frontend
npm install
npm run dev
```

Open your browser to the local Vite URL to explore the UI.
