# AI Personal Research Assistant

An AI-powered research assistant designed to help users investigate a topic, search the web, analyse uploaded PDF documents, and produce structured research responses grounded in retrieved evidence.

The project combines web search, document retrieval, hybrid search, and a multi-step analysis and verification workflow. It is built as a full-stack application with a FastAPI backend and a lightweight HTML/CSS/JavaScript interface.

> **Project status:** This repository describes a research-assistant prototype. Review the implementation and configuration in your local copy before presenting every listed capability as production-ready.

## Key Features

- **Web-assisted research:** Uses Tavily to retrieve web results relevant to a research question.
- **PDF document ingestion:** Extracts text from uploaded PDF documents using PyMuPDF.
- **Retrieval-augmented generation (RAG):** Retrieves relevant document context before generating an answer.
- **Hybrid retrieval:** Combines semantic retrieval from ChromaDB with BM25 keyword retrieval (`rank-bm25`).
- **Evidence relevance filtering:** Classifies retrieved material by its relevance to the research question so unrelated material can be excluded from analysis.
- **Claim verification workflow:** Checks generated claims against the available evidence and aims to exclude unsupported or contradicted statements.
- **Conversation history:** Stores local conversation history in SQLite.
- **Web interface:** Provides a browser-based interface served by the FastAPI application.

## Technology Stack

| Layer | Technologies |
|---|---|
| Backend API | Python, FastAPI, Uvicorn |
| LLM | OpenAI Responses API (`gpt-4.1-mini`, configurable) |
| Embeddings | OpenAI Embeddings API (`text-embedding-3-small`, configurable) |
| Web search | Tavily |
| PDF processing | PyMuPDF |
| Vector database | ChromaDB |
| Keyword retrieval | BM25 via `rank-bm25` |
| Conversation storage | SQLite |
| Frontend | HTML, CSS, JavaScript |

## System Architecture

The high-level flow is shown below. The rendered diagram is available as [`architecture.png`](architecture.png) and [`architecture.svg`](architecture.svg); the editable source is [`architecture.mmd`](architecture.mmd).

![AI Personal Research Assistant architecture](architecture.png)

```mermaid
flowchart TD
    U[User] --> UI[Browser UI\nHTML / CSS / JavaScript]
    UI --> API[FastAPI application\nUvicorn]
    API --> ORCH[Research orchestrator]

    ORCH --> ROUTE{Research inputs}
    ROUTE --> WEB[Tavily web search]
    ROUTE --> DOC[PDF ingestion\nPyMuPDF]
    DOC --> CHUNK[Text extraction and chunking]
    CHUNK --> EMB[OpenAI embeddings]
    EMB --> VDB[(ChromaDB vector store)]

    WEB --> EVID[Retrieved evidence]
    VDB --> VRET[Semantic retrieval]
    ORCH --> BM25[BM25 keyword retrieval]
    VRET --> HYB[Hybrid retrieval / ranking]
    BM25 --> HYB
    HYB --> EVID

    EVID --> REL[Evidence relevance filtering]
    REL --> AGENT[Research analysis / agent workflow]
    AGENT --> VERIFY[Claim-level verification]
    VERIFY --> REPORT[Structured research response]
    REPORT --> API
    API --> UI

    ORCH <--> HIST[(SQLite conversation history)]
    API --> CONFIG[Environment configuration\nAPI keys and model settings]
```

### Request lifecycle

1. A user submits a research question through the browser interface.
2. The FastAPI backend passes the request to the research orchestration layer.
3. The research workflow obtains relevant web material and, when supplied, retrieves context from indexed PDF documents.
4. Document retrieval combines semantic search from ChromaDB with BM25 keyword search.
5. Retrieved evidence is filtered for relevance before being used in analysis.
6. The analysis workflow drafts a response and checks claims against the available evidence.
7. The backend returns the structured result to the browser and stores conversation history locally in SQLite.

## Project Structure

The exact filenames can vary by implementation. The following reflects the current project layout discussed during development:

```text
AI_Personal_Research_Assistant/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── research.py
│   ├── documents.py
│   ├── history.py
│   ├── rag.py
│   ├── agents.py
│   └── orchestrator.py
├── static/
│   ├── index.html
│   ├── style.css
│   └── script.js
├── uploads/              # Local uploaded documents; do not commit private files
├── chroma_db/            # Generated local vector database; do not commit
├── research.db           # Local SQLite data; do not commit
├── .env                  # Local secrets; do not commit
├── .env.example          # Safe configuration template
├── .gitignore
└── requirements.txt
```

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/AI-Personal-Research-Assistant.git
cd AI-Personal-Research-Assistant
```

Replace `YOUR_USERNAME` with your GitHub username.

### 2. Create and activate a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a local `.env` file based on `.env.example`:

```bash
cp .env.example .env
```

Add your own API keys locally. **Never commit `.env` or paste API keys into GitHub.**

Example `.env.example`:

```env
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4.1-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
TAVILY_API_KEY=your_tavily_api_key
```

### 5. Run the application

If `app/main.py` exposes the FastAPI application as `app`, run:

```bash
uvicorn app.main:app --reload
```

Then open the local address printed by Uvicorn (commonly `http://127.0.0.1:8000`). If your entry point or application variable has a different name, adjust the command to match your code.

## Configuration

| Variable | Purpose |
|---|---|
| `OPENAI_API_KEY` | API key used for OpenAI model and embedding requests |
| `OPENAI_MODEL` | Chat/reasoning model identifier |
| `OPENAI_EMBEDDING_MODEL` | Embedding model identifier |
| `TAVILY_API_KEY` | API key used for web search |

Keep credentials in `.env` and ensure `.env` is listed in `.gitignore`.

## Engineering Focus

This project explores several practical AI integration concepts:

- Connecting external model and search APIs into one application.
- Building a retrieval pipeline over user-provided documents.
- Combining semantic and lexical retrieval methods.
- Separating evidence retrieval, relevance assessment, analysis, and verification into distinct stages.
- Maintaining local conversation state.
- Exposing the workflow through an API and browser interface.

## Limitations and Responsible Use

- Model-generated research can still contain errors. Evidence filtering and claim checks reduce risk but do not guarantee factual correctness.
- Web search coverage depends on the search provider, query quality, and source availability.
- PDF extraction quality depends on document structure; scanned PDFs may require OCR support that is not included unless separately implemented.
- The project is a research aid, not a substitute for expert review or primary-source verification.
- Do not upload confidential, copyrighted, or personally identifiable documents unless you have permission and an appropriate data-handling basis.
- API usage may incur charges under the providers' pricing and account terms.

## Future Improvements

- Add automated tests for retrieval, evidence filtering, verification, and API endpoints.
- Add OCR support for scanned PDFs.
- Add source-level and claim-level citation presentation in the UI.
- Add evaluation datasets and measurable retrieval/answer-quality benchmarks.
- Add authentication, rate limiting, and deployment hardening before public production use.
- Add configurable retrieval and verification thresholds with evaluation-based tuning.

## Screenshots

Add screenshots of the running application here. Avoid including API keys, private research documents, personal information, or local filesystem details.

## Author

**Your Name**  
AI Integration | Python | RAG | FastAPI | LLM Applications

---

If you use or extend this project, review the code and dependency licences and retain appropriate attribution.
