import pytest

from qa_log_explainer.classifier import classify
from qa_log_explainer.parser import TestResult


def make(detail: str, name: str = "test_x") -> TestResult:
    return TestResult(name=name, status="FAIL", timestamp="2026-01-01 10:00:00", details=[detail])


@pytest.mark.parametrize(
    "detail,category",
    [
        ("AssertionError: expected 5 but got 6", "assertion_mismatch"),
        ("NoSuchElementException: unable to locate element", "element_not_found"),
        ("HTTPError: 401 Unauthorized", "auth_failure"),
        ("HTTPError: 503 Service Unavailable", "network_error"),
        ("OperationalError: deadlock detected", "db_error"),
        ("connection refused on port 5432", "db_error"),
        ("IntegrityError: duplicate key value", "test_data"),
        ("ModuleNotFoundError: No module named 'x'", "environment_config"),
        ("TimeoutError: operation exceeded 30s, timed out", "timeout"),
        ("RuntimeError: something strange", "unknown"),
    ],
)
def test_categories(detail, category):
    rule, _ = classify(make(detail))
    assert rule.category == category


def test_selector_timeout_prefers_element_not_found_with_medium_confidence():
    rule, confidence = classify(make("TimeoutError: waiting for selector '#x' timed out"))
    assert rule.category == "element_not_found"
    assert confidence == "medium"


def test_unknown_has_low_confidence_and_needs_investigation():
    rule, confidence = classify(make("RuntimeError: odd"))
    assert confidence == "low" and rule.triage == "needs_investigation"
