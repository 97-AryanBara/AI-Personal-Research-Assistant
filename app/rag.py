import os
import re
import uuid
from pathlib import Path

import chromadb
from dotenv import load_dotenv
from openai import OpenAI
from rank_bm25 import BM25Okapi


# ========================================
# CONFIGURATION
# ========================================

load_dotenv()

ai_client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

EMBEDDING_MODEL = os.getenv(
    "OPENAI_EMBEDDING_MODEL",
    "text-embedding-3-small"
)

DB_PATH = Path(__file__).resolve().parent.parent / "chroma_db"

chroma_client = chromadb.PersistentClient(
    path=str(DB_PATH)
)

collection = chroma_client.get_or_create_collection(
    name="research_documents",
    metadata={"hnsw:space": "cosine"}
)


# ========================================
# TEXT CHUNKING
# ========================================

def chunk_text(text, chunk_size=1200, overlap=200):

    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunking configuration")

    chunks = []

    start = 0

    while start < len(text):

        end = start + chunk_size

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        start += chunk_size - overlap

    return chunks


# ========================================
# TEXT TOKENIZATION FOR BM25
# ========================================

def tokenize(text):

    return re.findall(
        r"[a-zA-Z0-9_]+",
        text.lower()
    )


# ========================================
# EMBEDDING GENERATION
# ========================================

def generate_embeddings(texts):

    embeddings = []

    for i in range(0, len(texts), 64):

        batch = texts[i:i + 64]

        response = ai_client.embeddings.create(
            model=EMBEDDING_MODEL,
            input=batch
        )

        embeddings.extend([
            item.embedding
            for item in response.data
        ])

    return embeddings


# ========================================
# PDF INDEXING
# ========================================

def index_pdf(session_id, filename, pages):

    records = []

    for page in pages:

        page_number = page["page"]
        page_text = page["text"]

        chunks = chunk_text(page_text)

        for chunk_index, chunk in enumerate(chunks):

            records.append({
                "text": chunk,
                "page": page_number,
                "chunk_index": chunk_index
            })

    if not records:
        raise ValueError("No indexable text found")

    texts = [
        record["text"]
        for record in records
    ]

    embeddings = generate_embeddings(texts)

    ids = []
    metadatas = []

    for record in records:

        ids.append(str(uuid.uuid4()))

        metadatas.append({
            "session_id": session_id,
            "filename": filename,
            "page": record["page"],
            "chunk_index": record["chunk_index"]
        })

    for i in range(0, len(records), 100):

        collection.add(
            ids=ids[i:i + 100],
            embeddings=embeddings[i:i + 100],
            documents=texts[i:i + 100],
            metadatas=metadatas[i:i + 100]
        )

    return len(records)


# ========================================
# RECIPROCAL RANK FUSION
# ========================================

def reciprocal_rank_fusion(
    ranked_lists,
    k=60
):

    scores = {}

    for ranked_list in ranked_lists:

        for rank, item_id in enumerate(ranked_list, start=1):

            if item_id not in scores:
                scores[item_id] = 0

            scores[item_id] += 1 / (k + rank)

    return sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )


# ========================================
# HYBRID RETRIEVAL
# ========================================

def retrieve_relevant_chunks(
    session_id,
    query,
    top_k=5
):

    if top_k <= 0:
        return []

    # ------------------------------------
    # LOAD SESSION DOCUMENTS
    # ------------------------------------

    stored_documents = collection.get(
        where={
            "session_id": session_id
        },
        include=[
            "documents",
            "metadatas"
        ]
    )

    documents = stored_documents.get("documents") or []
    metadatas = stored_documents.get("metadatas") or []
    ids = stored_documents.get("ids") or []

    if not documents:
        return []

    # ------------------------------------
    # METHOD 1: SEMANTIC SEARCH
    # ------------------------------------

    query_embedding = generate_embeddings([query])[0]

    candidate_count = min(
        len(documents),
        max(top_k * 4, 20)
    )

    vector_results = collection.query(
        query_embeddings=[query_embedding],
        n_results=candidate_count,
        where={
            "session_id": session_id
        },
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    vector_ids = (
        vector_results.get("ids") or [[]]
    )[0]

    vector_distances = (
        vector_results.get("distances") or [[]]
    )[0]

    # ------------------------------------
    # METHOD 2: BM25 KEYWORD SEARCH
    # ------------------------------------

    tokenized_documents = [
        tokenize(document)
        for document in documents
    ]

    bm25 = BM25Okapi(tokenized_documents)

    tokenized_query = tokenize(query)

    bm25_scores = bm25.get_scores(tokenized_query)

    keyword_indices = sorted(
        range(len(bm25_scores)),
        key=lambda i: bm25_scores[i],
        reverse=True
    )[:candidate_count]

    keyword_ids = [
        ids[i]
        for i in keyword_indices
    ]

    # ------------------------------------
    # METHOD 3: RANK FUSION
    # ------------------------------------

    fused_results = reciprocal_rank_fusion([
        vector_ids,
        keyword_ids
    ])

    # ------------------------------------
    # BUILD FINAL RESULTS
    # ------------------------------------

    document_lookup = {
        ids[i]: {
            "text": documents[i],
            "metadata": metadatas[i]
        }
        for i in range(len(ids))
    }

    distance_lookup = {
        vector_ids[i]: vector_distances[i]
        for i in range(len(vector_ids))
    }

    retrieved = []

    for item_id, fusion_score in fused_results[:top_k]:

        record = document_lookup.get(item_id)

        if not record:
            continue

        metadata = record["metadata"]

        retrieved.append({

            "text": record["text"],

            "filename": metadata["filename"],

            "page": metadata["page"],

            "chunk_index": metadata["chunk_index"],

            "fusion_score": fusion_score,

            "distance": distance_lookup.get(item_id),

            "retrieval_method": "hybrid"

        })

    return retrieved


# ========================================
# DELETE SESSION DOCUMENTS
# ========================================

def delete_session_documents(session_id):

    existing = collection.get(
        where={
            "session_id": session_id
        },
        limit=1
    )

    if existing["ids"]:

        collection.delete(
            where={
                "session_id": session_id
            }
        )
