
from .agents import (
    research_agent,
    document_agent,
    classify_evidence_relevance,
    analysis_agent,
    verification_agent
)


def run_research(query, session_id):

    agent_status = []

    # =====================================
    # STEP 1: WEB RESEARCH
    # =====================================

    research_result = research_agent(query)

    web_evidence = research_result["evidence"]

    agent_status.append({
        "agent": "Research Agent",
        "status": "completed"
    })

    # =====================================
    # STEP 2: DOCUMENT RETRIEVAL
    # =====================================

    document_result = document_agent(
        session_id,
        query
    )

    document_evidence = document_result["evidence"]

    agent_status.append({
        "agent": "Document Agent",
        "status": "completed"
    })

    # =====================================
    # STEP 3: EVIDENCE RELEVANCE FILTER
    # =====================================

    relevance_result = classify_evidence_relevance(
        query,
        web_evidence,
        document_evidence
    )

    web_evidence = relevance_result["web_evidence"]

    document_evidence = relevance_result["document_evidence"]

    agent_status.append({
        "agent": "Evidence Relevance Filter",
        "status": (
            "completed"
            if relevance_result["filter_error"] is None
            else "failed_closed"
        )
    })

    # =====================================
    # STEP 4: RESEARCH ANALYSIS
    # =====================================

    if relevance_result["filter_error"]:

        draft_report = (
            "# Research Report\n\n"
            "The evidence relevance filter could not classify "
            "the retrieved sources reliably. The system has "
            "withheld the evidence rather than risk combining "
            "unrelated sources."
        )

        analysis_result = {
            "report": draft_report
        }

    elif not web_evidence and not document_evidence:

        draft_report = (
            "# Research Report\n\n"
            "No retrieved web pages or uploaded-document "
            "passages were classified as sufficiently relevant "
            "to answer this question. Please refine the question "
            "or provide more directly relevant documents."
        )

        analysis_result = {
            "report": draft_report
        }

    else:

        analysis_result = analysis_agent(
            query,
            web_evidence,
            document_evidence
        )

    agent_status.append({
        "agent": "Analysis Agent",
        "status": "completed"
    })

    # =====================================
    # STEP 5: CLAIM-LEVEL VERIFICATION
    # =====================================

    verification_result = verification_agent(
        query,
        analysis_result["report"],
        web_evidence,
        document_evidence
    )

    agent_status.append({
        "agent": "Verification Agent",
        "status": verification_result.get(
            "verification_summary", {}
        ).get(
            "status",
            "completed"
        )
    })

    # =====================================
    # STEP 6: PREPARE SOURCE REGISTER
    # =====================================

    all_sources = []

    for item in web_evidence:

        all_sources.append({
            "type": "web",
            "reference": item["reference"],
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "relevance": item.get("relevance", "")
        })

    for item in document_evidence:

        all_sources.append({
            "type": "document",
            "reference": item["reference"],
            "title": item.get("filename", ""),
            "page": item.get("page"),
            "relevance": item.get("relevance", "")
        })

    # =====================================
    # STEP 7: RETURN RESULTS
    # =====================================

    return {
        "answer": verification_result["final_report"],

        "sources": all_sources,

        "retrieved_chunks": len(document_evidence),

        "agents": agent_status,

        "verification": verification_result.get(
            "verification_summary",
            {}
        ),

        "evidence_filter": {
            "classifications": relevance_result["classifications"],
            "error": relevance_result["filter_error"]
        }
    }
