"""
Unit and Integration tests for Benchmark Evaluation Suite.
"""

import pytest
from lead_personalizer.evaluation.benchmark import EvaluationBenchmark, EVAL_DATASET


def test_eval_dataset_size():
    assert len(EVAL_DATASET) >= 20, f"Benchmark dataset should contain >= 20 annotated leads, got {len(EVAL_DATASET)}"


def test_retrieval_benchmark_high_performance():
    retrieval_res = EvaluationBenchmark.run_retrieval_benchmark()
    assert retrieval_res.total_queries == len(EVAL_DATASET)
    assert retrieval_res.hit_at_1_count >= 20, f"Expected Hit@1 >= 20, got {retrieval_res.hit_at_1_count}"
    assert retrieval_res.hit_at_3_count >= 23, f"Expected Hit@3 >= 23, got {retrieval_res.hit_at_3_count}"
    assert retrieval_res.mrr_score >= 0.90, f"Expected MRR >= 0.90, got {retrieval_res.mrr_score}"
    assert retrieval_res.avg_latency_ms < 100.0, f"Expected average latency < 100ms, got {retrieval_res.avg_latency_ms}ms"


def test_generation_guardrail_eval():
    gen_res = EvaluationBenchmark.run_generation_guardrail_eval()
    assert gen_res.total_campaigns_evaluated == len(EVAL_DATASET)
    assert gen_res.linkedin_char_limit_pass_rate == "100.0%"
    assert gen_res.banned_cliches_detected_count == 0
    assert gen_res.banned_cliches_rate == "0.0%"
    assert gen_res.word_count_compliance_rate == "100.0%"
    assert float(gen_res.grounding_faithfulness_rate.rstrip("%")) >= 95.0
