from agents.correction import CorrectionAgent, MAX_CORRECTION_CYCLES
from agents.validation import ValidationAgent


def test_correction_retry_limit():
    agent = CorrectionAgent()
    result = agent.run({"validation": {"passed": False, "blocking_failures": [{"check_name": "x", "details": "fail"}]}, "correction_cycles": MAX_CORRECTION_CYCLES})
    assert result.status == "requires_human_review"
    assert result.output["escalate"] is True


def test_validation_does_not_trust_empty_model():
    result = ValidationAgent().run({"model": {"model": {}, "sql": ""}})
    assert result.status == "failed"
    assert result.output["passed"] is False
