"""
FastAPI Backend for AI Lead Personalizer & Multi-Channel Outreach Studio.
Includes RAG (Retrieval-Augmented Generation) Knowledge Base Management.
"""

import os
import sys
import json
import io
import csv
import time
from typing import List, Optional, Dict, Any
from pathlib import Path

# Ensure utf-8 encoding for stdout
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field

# Local imports from lead_personalizer
from lead_personalizer.models.lead import LeadProfile, SenderContext
from lead_personalizer.models.outreach import PersonalizedOutreachCampaign
from lead_personalizer.engine.generator import PersonalizationGenerator
from lead_personalizer.engine.rag import KnowledgeRetriever, KnowledgeDocument, RetrievalResult
from lead_personalizer.engine.grounding import GroundingVerifier
from lead_personalizer.evaluation.benchmark import EvaluationBenchmark
from lead_personalizer.connectors.lead_loader import load_leads_from_json, load_leads_from_csv

BASE_DIR = Path(__file__).resolve().parent
SAMPLES_PATH = BASE_DIR / "lead_personalizer" / "samples" / "leads.json"
OUTPUT_DIR = BASE_DIR / "output"
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

# Ensure output directory exists
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
STATIC_DIR.mkdir(parents=True, exist_ok=True)
(STATIC_DIR / "css").mkdir(parents=True, exist_ok=True)
(STATIC_DIR / "js").mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="AI Lead Personalizer & Campaign Studio",
    description="Intelligent B2B Multi-Channel Outreach Engine with RAG Knowledge Retrieval",
    version="2.1.0",
)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# Default sender context
DEFAULT_SENDER = SenderContext(
    sender_name="Alex Mercer",
    sender_title="Growth & Solutions Lead",
    sender_company="Nexus Technologies",
    value_proposition="automates data workflows and cuts operational latency by 40% with zero DevOps disruption",
    social_proof="Helped 45+ enterprise teams reduce workflow turnaround time by 60% without adding headcount.",
)


# --- Request Schemas ---
class CampaignRequest(BaseModel):
    lead: LeadProfile
    sender: SenderContext
    use_rag: bool = True


class BatchCampaignRequest(BaseModel):
    leads: List[LeadProfile]
    sender: SenderContext
    use_rag: bool = True


class ExportRequest(BaseModel):
    campaign: Dict[str, Any]
    format: str = Field("json", description="'csv', 'json', or 'md'")


class RAGSearchRequest(BaseModel):
    query: str = Field(..., description="Query text to search knowledge base")
    top_k: int = Field(3, ge=1, le=10)


class AddDocRequest(BaseModel):
    id: Optional[str] = None
    title: str
    industry: str
    client_name: str = "Enterprise Client"
    key_metrics: str
    summary: str
    content: str
    tags: List[str] = []


# --- Core Web Endpoints ---
@app.get("/", response_class=HTMLResponse)
async def serve_index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/api/status")
async def get_system_status():
    has_openai = bool(os.getenv("OPENAI_API_KEY"))
    has_groq = bool(os.getenv("GROQ_API_KEY"))
    ollama_model = os.getenv("LLM_MODEL", "qwen2.5:3b")

    if has_openai:
        active_engine = "OpenAI API"
    elif has_groq:
        active_engine = "Groq High-Speed LLM"
    else:
        active_engine = f"Ollama ({ollama_model}) with Offline Fallback"

    samples_count = 0
    if SAMPLES_PATH.exists():
        try:
            samples_count = len(load_leads_from_json(str(SAMPLES_PATH)))
        except Exception:
            pass

    retriever = KnowledgeRetriever()
    indexed_docs = len(retriever.list_documents())

    return {
        "status": "ready",
        "engine": active_engine,
        "sample_leads_available": samples_count,
        "rag_knowledge_docs": indexed_docs,
        "retrieval_architecture": "Hybrid Dense Vectors (all-MiniLM-L6-v2) + BM25 Okapi + Reciprocal Rank Fusion (RRF)",
        "anti_fluff_guardrails": "Active (Enforced)",
        "factual_grounding": "Active (Automatic Hallucination Verification & Repair)",
        "supported_channels": [
            "LinkedIn Connection Note (<= 300 chars)",
            "LinkedIn Direct Message",
            "Cold Email Suite",
            "Follow-up Bump",
            "Elevator Pitch",
        ],
    }


@app.get("/api/benchmark")
async def run_evaluation_benchmark():
    """Runs the 25-query production evaluation benchmark suite."""
    try:
        results = EvaluationBenchmark.run_full_suite()
        return results.model_dump()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Benchmark execution failed: {str(e)}")


class GroundingVerifyRequest(BaseModel):
    text: str
    doc_id: Optional[str] = None
    social_proof: Optional[str] = None
    value_proposition: Optional[str] = None


@app.post("/api/verify-grounding")
async def verify_grounding_endpoint(payload: GroundingVerifyRequest):
    """Verifies arbitrary text against knowledge base evidence."""
    try:
        retriever = KnowledgeRetriever()
        doc = retriever.get_document(payload.doc_id) if payload.doc_id else None
        report = GroundingVerifier.verify_grounding(
            generated_text=payload.text,
            retrieved_doc=doc,
            sender_context_proof=payload.social_proof,
            sender_value_proposition=payload.value_proposition,
        )
        return report.model_dump()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Verification failed: {str(e)}")


@app.get("/api/sample-leads")
async def get_sample_leads():
    if SAMPLES_PATH.exists():
        try:
            leads = load_leads_from_json(str(SAMPLES_PATH))
            return [l.model_dump() for l in leads]
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to load sample leads: {e}")
    return []


@app.get("/api/sender-context")
async def get_default_sender():
    return DEFAULT_SENDER.model_dump()


# --- Campaign Generation Endpoints ---
@app.post("/api/generate-campaign")
async def generate_campaign(payload: CampaignRequest):
    try:
        generator = PersonalizationGenerator()
        campaign: PersonalizedOutreachCampaign = generator.generate_campaign(
            lead=payload.lead, sender=payload.sender, use_rag=payload.use_rag
        )
        return campaign.model_dump()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Campaign generation failed: {str(e)}")


@app.post("/api/batch-generate")
async def batch_generate(payload: BatchCampaignRequest):
    try:
        generator = PersonalizationGenerator()
        campaigns = []
        for lead in payload.leads:
            c = generator.generate_campaign(
                lead=lead, sender=payload.sender, use_rag=payload.use_rag
            )
            campaigns.append(c.model_dump())
        return campaigns
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch generation failed: {str(e)}")


# --- RAG Knowledge Base Endpoints ---
@app.get("/api/knowledge")
async def list_knowledge_documents():
    retriever = KnowledgeRetriever()
    return [doc.model_dump() for doc in retriever.list_documents()]


@app.post("/api/knowledge")
async def add_knowledge_document(payload: AddDocRequest):
    try:
        retriever = KnowledgeRetriever()
        doc_id = payload.id or f"doc_{int(time.time())}"
        doc = KnowledgeDocument(
            id=doc_id,
            title=payload.title,
            industry=payload.industry,
            client_name=payload.client_name,
            key_metrics=payload.key_metrics,
            summary=payload.summary,
            content=payload.content,
            tags=payload.tags,
        )
        retriever.add_document(doc)
        return doc.model_dump()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save document: {e}")


@app.delete("/api/knowledge/{doc_id}")
async def delete_knowledge_document(doc_id: str):
    retriever = KnowledgeRetriever()
    success = retriever.delete_document(doc_id)
    if not success:
        raise HTTPException(status_code=404, detail="Document not found")
    return {"status": "deleted", "id": doc_id}


@app.post("/api/knowledge/search")
async def search_knowledge_base(payload: RAGSearchRequest):
    retriever = KnowledgeRetriever()
    results = retriever.search(query=payload.query, top_k=payload.top_k)
    return [r.model_dump() for r in results]


# --- Exporting Endpoints ---
@app.post("/api/export")
async def export_campaign(payload: ExportRequest):
    fmt = payload.format.lower()
    c = payload.campaign

    if fmt == "json":
        json_str = json.dumps(c, indent=2, ensure_ascii=False)
        return Response(
            content=json_str,
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=outreach_{c.get('lead_id', 'lead')}.json"},
        )

    elif fmt == "csv":
        output = io.StringIO()
        fieldnames = [
            "lead_id", "lead_name", "company_name", "chosen_tone",
            "retrieved_case_study", "rag_match_score", "retrieved_proof_point",
            "linkedin_connection_request", "linkedin_direct_message",
            "cold_email_subject_1", "cold_email_subject_2", "cold_email_subject_3",
            "cold_email_body", "follow_up_message", "sales_pitch_snippet"
        ]
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        subjs = c.get("cold_email_subject_lines", [])
        writer.writerow({
            "lead_id": c.get("lead_id", ""),
            "lead_name": c.get("lead_name", ""),
            "company_name": c.get("company_name", ""),
            "chosen_tone": c.get("chosen_tone", ""),
            "retrieved_case_study": c.get("retrieved_case_study", ""),
            "rag_match_score": c.get("rag_match_score", ""),
            "retrieved_proof_point": c.get("retrieved_proof_point", ""),
            "linkedin_connection_request": c.get("linkedin_connection_request", ""),
            "linkedin_direct_message": c.get("linkedin_direct_message", ""),
            "cold_email_subject_1": subjs[0] if len(subjs) > 0 else "",
            "cold_email_subject_2": subjs[1] if len(subjs) > 1 else "",
            "cold_email_subject_3": subjs[2] if len(subjs) > 2 else "",
            "cold_email_body": c.get("cold_email_body", ""),
            "follow_up_message": c.get("follow_up_message", ""),
            "sales_pitch_snippet": c.get("sales_pitch_snippet", ""),
        })
        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=outreach_{c.get('lead_id', 'lead')}.csv"},
        )

    elif fmt in ["md", "markdown"]:
        lines = [
            f"# 📬 Personalized Outreach Campaign: {c.get('lead_name')} ({c.get('company_name')})\n\n",
            f"**Calibrated Tone:** `{c.get('chosen_tone')}`\n",
            f"**Anchored Hooks:** {', '.join(c.get('key_hooks_identified', []))}\n\n",
        ]
        if c.get("retrieved_case_study"):
            lines.append(f"**📚 RAG Retrieved Evidence:** `{c.get('retrieved_case_study')}` (Match: {c.get('rag_match_score')})\n")
            lines.append(f"> *Proof Point:* {c.get('retrieved_proof_point')}\n\n")

        lines.extend([
            f"### 🔗 1. LinkedIn Connection Request ({len(c.get('linkedin_connection_request', ''))} chars / max 300)\n",
            f"> {c.get('linkedin_connection_request')}\n\n",
            f"### 💬 2. LinkedIn Direct Message\n```text\n{c.get('linkedin_direct_message')}\n```\n\n",
            "### 📧 3. Cold Email Subject Line Angles\n",
        ])
        for idx, s in enumerate(c.get("cold_email_subject_lines", []), 1):
            lines.append(f"{idx}. `{s}`\n")
        lines.append(f"\n### 📧 Cold Email Body\n```text\n{c.get('cold_email_body')}\n```\n\n")
        lines.append(f"### 🔄 4. Follow-Up Bump Message\n```text\n{c.get('follow_up_message')}\n```\n\n")
        lines.append(f"### ⚡ 5. Tailored 1-Sentence Elevator Pitch\n> *\"{c.get('sales_pitch_snippet')}\"*\n")

        md_content = "".join(lines)
        return Response(
            content=md_content,
            media_type="text/markdown",
            headers={"Content-Disposition": f"attachment; filename=outreach_{c.get('lead_id', 'lead')}.md"},
        )

    else:
        raise HTTPException(status_code=400, detail="Unsupported format. Choose 'csv', 'json', or 'md'")


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    print(f"\n🎯 Starting AI Lead Personalizer Studio with RAG at http://127.0.0.1:{port}\n")
    uvicorn.run("web_app:app", host="127.0.0.1", port=port, reload=True)
