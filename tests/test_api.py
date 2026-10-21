"""
Integration tests for FastAPI endpoints in web_app.py.
"""

import pytest
from fastapi.testclient import TestClient
from web_app import app

client = TestClient(app)


def test_index_page():
    response = client.get("/")
    assert response.status_code == 200
    assert "AI Lead Personalizer" in response.text


def test_api_status():
    response = client.get("/api/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"
    assert data["rag_knowledge_docs"] >= 25
    assert "Hybrid" in data["retrieval_architecture"]


def test_api_knowledge_list():
    response = client.get("/api/knowledge")
    assert response.status_code == 200
    docs = response.json()
    assert len(docs) >= 25


def test_api_benchmark():
    response = client.get("/api/benchmark")
    assert response.status_code == 200
    data = response.json()
    assert "retrieval_eval" in data
    assert "generation_eval" in data
    assert data["retrieval_eval"]["hit_at_1_count"] >= 20
    assert data["generation_eval"]["banned_cliches_detected_count"] == 0


def test_api_verify_grounding():
    payload = {
        "text": "Recently for SecurCloud IAM, we removed 18,000+ inactive over-privileged IAM permissions.",
        "doc_id": "cs_14",
    }
    response = client.post("/api/verify-grounding", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["is_grounded"] is True


def test_api_generate_campaign():
    payload = {
        "lead": {
            "id": "lead_test",
            "name": "David Miller",
            "job_title": "CTO",
            "company_name": "HealthPulse Diagnostics",
            "industry": "Healthcare & Life Sciences",
            "company_needs": [
                "HIPAA-compliant streaming ingestion for remote patient telemetry",
                "FHIR interoperability",
            ],
            "recent_activities": ["Published paper on medical device security"],
            "professional_background": "Former VP at Cerner",
            "lead_intent": "warm",
        },
        "sender": {
            "sender_name": "Alex Mercer",
            "sender_title": "Growth & Solutions Lead",
            "sender_company": "Nexus Technologies",
            "value_proposition": "automates data workflows and cuts operational latency by 40% with zero DevOps disruption",
            "social_proof": "Helped 45+ enterprise teams reduce workflow turnaround time by 60% without adding headcount.",
        },
        "use_rag": True,
    }
    response = client.post("/api/generate-campaign", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["lead_name"] == "David Miller"
    assert len(data["linkedin_connection_request"]) <= 300
    assert data["retrieved_case_study"] is not None
    assert data["is_grounded"] is True
