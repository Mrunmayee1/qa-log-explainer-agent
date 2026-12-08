import json
from types import SimpleNamespace

from qa_log_explainer.explainer import ClaudeExplainer, DemoExplainer, get_explainer
from qa_log_explainer.parser import TestResult


def failing(detail="AssertionError: expected 1 but got 2") -> TestResult:
    return TestResult("test_x", "FAIL", "2026-01-01 10:00:00", 1.0, [detail])


class FakeClient:
    """Mimics anthropic.Anthropic().messages.create without any network."""

    def __init__(self, reply=None, error=None):
        self.calls = []
        self.messages = self
        self._reply, self._error = reply, error

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self._error:
            raise self._error
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=self._reply)])


GOOD = {
    "category": "assertion_mismatch",
    "triage": "product_bug",
    "confidence": "high",
    "summary": "Total is wrong.",
    "likely_cause": "Discount not applied.",
    "suggested_actions": ["Check the coupon service", "Re-run"],
}


def test_demo_explainer_is_deterministic_and_offline():
    a = DemoExplainer().explain(failing())
    b = DemoExplainer().explain(failing())
    assert a == b and a.source == "demo" and a.suggested_actions


def test_claude_explainer_parses_clean_json():
    client = FakeClient(json.dumps(GOOD))
    e = ClaudeExplainer(client, model="test-model").explain(failing())
    assert e.source == "claude" and e.summary == "Total is wrong."
    assert client.calls[0]["model"] == "test-model"


def test_claude_explainer_handles_code_fences_and_chatter():
    client = FakeClient("Sure!\n```json\n" + json.dumps(GOOD) + "\n```")
    assert ClaudeExplainer(client).explain(failing()).source == "claude"


def test_invalid_enum_values_are_sanitised():
    bad = dict(GOOD, category="made_up", triage="???", confidence="certain")
    e = ClaudeExplainer(FakeClient(json.dumps(bad))).explain(failing())
    assert (e.category, e.triage, e.confidence) == ("unknown", "needs_investigation", "low")


def test_malformed_json_falls_back_to_demo():
    e = ClaudeExplainer(FakeClient("I cannot do that")).explain(failing())
    assert e.source == "demo-fallback" and e.category == "assertion_mismatch"


def test_api_error_falls_back_to_demo():
    e = ClaudeExplainer(FakeClient(error=RuntimeError("rate limited"))).explain(failing())
    assert e.source == "demo-fallback"


def test_prompt_is_redacted_and_log_is_wrapped_as_data():
    client = FakeClient(json.dumps(GOOD))
    ClaudeExplainer(client).explain(failing("401 for qa@example.com password=hunter2"))
    prompt = client.calls[0]["messages"][0]["content"]
    assert "qa@example.com" not in prompt and "hunter2" not in prompt
    assert prompt.startswith("<log>")


def test_no_api_key_means_demo_mode(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert get_explainer().mode == "demo"


def test_force_demo_ignores_api_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-not-real")
    assert get_explainer(force_demo=True).mode == "demo"
