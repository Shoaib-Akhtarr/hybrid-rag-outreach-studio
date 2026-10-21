"""
Unit tests for Factual Grounding & Hallucination Prevention Engine.
"""

import pytest
from lead_personalizer.engine.grounding import GroundingVerifier
from lead_personalizer.engine.rag import KnowledgeDocument


@pytest.fixture
def sample_case_study():
    return KnowledgeDocument(
        id="cs_test",
        title="Enterprise Cloud Optimization",
        industry="B2B Cloud SaaS",
        client_name="ScaleMesh",
        key_metrics="Reduced latency by 42% and saved 35+ weekly DevOps hours",
        summary="Optimized Kubernetes cluster scaling.",
        content="ScaleMesh cut compute bill by $1.2M annually while maintaining 99.99% uptime.",
        tags=["cloud", "kubernetes"],
    )


def test_metric_extraction():
    sample_text = (
        "We achieved a 78% reduction in costs, saved $1.8M annually, "
        "boosted throughput by 4.2x, and trimmed 35+ hours of manual reviews."
    )
    metrics = GroundingVerifier.extract_metrics(sample_text)
    assert "78%" in metrics
    assert "$1.8M" in metrics
    assert "4.2x" in metrics
    assert any("35+" in m and "hours" in m for m in metrics)


def test_grounding_verification_valid(sample_case_study):
    generated_text = (
        "Recently for ScaleMesh, we reduced latency by 42% and cut annual cloud compute spend by $1.2M."
    )
    report = GroundingVerifier.verify_grounding(
        generated_text=generated_text,
        retrieved_doc=sample_case_study,
        sender_context_proof="Helped 45+ teams achieve 99.99% uptime",
    )
    assert report.is_grounded is True
    assert len(report.hallucinated_metrics) == 0
    assert "42%" in report.verified_metrics
    assert "$1.2M" in report.verified_metrics
    assert report.grounding_score == 1.0


def test_grounding_verification_detects_hallucination(sample_case_study):
    # '88%' and '$9.5M' were NOT in the case study!
    hallucinated_text = (
        "Recently for ScaleMesh, we cut latency by 88% and saved $9.5M in operational waste."
    )
    report = GroundingVerifier.verify_grounding(
        generated_text=hallucinated_text,
        retrieved_doc=sample_case_study,
        auto_repair=False,
    )
    assert report.is_grounded is False
    assert len(report.hallucinated_metrics) > 0
    assert any("88%" in h for h in report.hallucinated_metrics)
    assert any("9.5M" in h for h in report.hallucinated_metrics)


def test_grounding_repair_replaces_hallucinations(sample_case_study):
    hallucinated_text = (
        "Recently for ScaleMesh, we cut latency by 88%."
    )
    repaired = GroundingVerifier.apply_grounding_repair(
        text=hallucinated_text,
        hallucinated_tokens=["88%"],
        retrieved_doc=sample_case_study,
    )
    # The hallucinated number should be replaced with the ground-truth metric (42%)
    assert "88%" not in repaired
    assert "42%" in repaired
