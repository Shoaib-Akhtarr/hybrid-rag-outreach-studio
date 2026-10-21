"""
Unit tests for Hybrid RAG Engine (Dense Vector + BM25Okapi + RRF).
"""

import pytest
from lead_personalizer.engine.rag import KnowledgeRetriever, KnowledgeDocument, RetrievalResult
from lead_personalizer.models.lead import LeadProfile


@pytest.fixture
def retriever():
    return KnowledgeRetriever()


def test_knowledge_base_loaded(retriever):
    docs = retriever.list_documents()
    assert len(docs) >= 25, f"Expected at least 25 knowledge docs, got {len(docs)}"
    for doc in docs:
        assert doc.id
        assert doc.title
        assert doc.industry
        assert doc.key_metrics
        assert len(doc.tags) > 0


def test_hybrid_retrieval_kubernetes(retriever):
    lead = LeadProfile(
        id="test_cloud",
        name="Marcus Vance",
        job_title="VP of Engineering",
        company_name="CloudMesh",
        industry="B2B Cloud SaaS",
        company_needs=["Reducing multi-tenant Kubernetes latency spikes during peak 50M API traffic", "DevOps team burnout"],
    )
    result = retriever.retrieve_for_lead(lead)
    assert result is not None
    assert result.document.id == "case_cloud_01"
    assert "Kubernetes" in result.document.title or "Latency" in result.document.title
    assert result.rrf_score > 0
    assert "Hybrid" in result.retrieval_mode


def test_hybrid_retrieval_fintech_fraud(retriever):
    lead = LeadProfile(
        id="test_fintech",
        name="Elena Rostova",
        job_title="Head of Risk & Fraud Operations",
        company_name="PayStream Global",
        industry="FinTech & Payments",
        company_needs=["Reducing false-positive decline rates for cross-border transactions", "AML investigation workflows"],
    )
    result = retriever.retrieve_for_lead(lead)
    assert result is not None
    assert result.document.id == "case_fintech_01"
    assert "Fraud" in result.document.title or "AML" in result.document.title


def test_top_k_search(retriever):
    results = retriever.search(query="HIPAA compliant patient telemetry data ingestion pipeline", top_k=3)
    assert len(results) == 3
    # The top result should be the healthtech telemetry case study
    assert results[0].document.id == "case_health_04"
    assert results[0].rrf_score >= results[1].rrf_score
    assert results[1].rrf_score >= results[2].rrf_score
