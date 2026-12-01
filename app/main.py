
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .orchestrator import run_research
from .documents import extract_pdf_pages
from .history import (
    save_message,
    get_history,
    clear_history
)

from .rag import (
    index_pdf,
    retrieve_relevant_chunks,
    delete_session_documents
)

app = FastAPI(
    title="AI Personal Research Assistant"
)


class ResearchRequest(BaseModel):
    query: str
    session_id: str = "default"


@app.get("/")
def home():

    return FileResponse("static/index.html")


# --------------------------------
# PDF UPLOAD AND RAG INDEXING
# --------------------------------

@app.post("/upload")
async def upload_pdf(
    file: UploadFile = File(...),
    session_id: str = "default"
):

    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            400,
            "Only PDF files are supported"
        )

    content = await file.read()

    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(
            413,
            "PDF must be under 10 MB"
        )

    try:

        pages = extract_pdf_pages(content)

        if not pages:
            raise HTTPException(
                400,
                "No extractable text found"
            )

        chunk_count = index_pdf(
            session_id=session_id,
            filename=file.filename,
            pages=pages
        )

        return {
            "message": "PDF indexed successfully",
            "filename": file.filename,
            "pages_extracted": len(pages),
            "chunks_indexed": chunk_count
        }

    except HTTPException:
        raise

    except Exception as error:

        raise HTTPException(
            500,
            f"Document indexing failed: {error}"
        )


# --------------------------------
# RAG-BASED RESEARCH
# --------------------------------

@app.post("/research")
def research(request: ResearchRequest):

    query = request.query.strip()

    if not query:
        raise HTTPException(
            400,
            "Enter a research question"
        )

    try:

        # Execute all four AI agents
        result = run_research(
            query=query,
            session_id=request.session_id
        )

        # Save conversation history
        save_message(
            request.session_id,
            "user",
            query
        )

        save_message(
            request.session_id,
            "assistant",
            result["answer"]
        )

        return {
            "answer": result["answer"],
            "sources": result["sources"],
            "retrieved_chunks": result["retrieved_chunks"],
            "agents": result["agents"]
        }

    except Exception as error:

        print("Research orchestration error:", error)

        raise HTTPException(
            500,
            "Research orchestration failed: " + str(error)
        )


# --------------------------------
# CONVERSATION HISTORY
# --------------------------------

@app.get("/history/{session_id}")
def history(session_id: str):

    return {
        "history": get_history(session_id)
    }


# --------------------------------
# CLEAR SESSION
# --------------------------------

@app.delete("/history/{session_id}")
def delete_history(session_id: str):

    clear_history(session_id)

    delete_session_documents(session_id)

    return {
        "message": "Conversation and document index cleared"
    }


# --------------------------------
# FRONTEND
# --------------------------------

app.mount(
    "/static",
    StaticFiles(directory="static"),
    name="static"
)
