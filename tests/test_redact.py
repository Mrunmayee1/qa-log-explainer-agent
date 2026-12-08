from qa_log_explainer.redact import redact


def test_redacts_email_ip_and_tokens():
    text = "user qa@example.com from 10.1.2.3 sent Bearer abcdef123456789 and sk-abc123def456ghi789"
    out = redact(text)
    assert "qa@example.com" not in out
    assert "10.1.2.3" not in out
    assert "abcdef123456789" not in out
    assert "sk-abc123def456ghi789" not in out


def test_redacts_key_value_secrets():
    out = redact("password=hunter2 api_key: abc123")
    assert "hunter2" not in out and "abc123" not in out


def test_leaves_normal_text_alone():
    text = "AssertionError: expected total 90.00 but got 100.00"
    assert redact(text) == text
