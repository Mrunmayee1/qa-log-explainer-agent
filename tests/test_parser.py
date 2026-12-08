from pathlib import Path

from qa_log_explainer.parser import parse_log, signature

LOG = Path(__file__).parent.parent / "sample_logs" / "checkout_run.log"


def test_parses_all_results_and_ignores_banners():
    results = parse_log(LOG.read_text())
    assert len(results) == 15
    assert sum(r.status == "PASS" for r in results) == 4
    assert sum(r.failed for r in results) == 10


def test_detail_lines_attach_to_the_right_test():
    results = {r.name: r for r in parse_log(LOG.read_text())}
    coupon = results["test_checkout_applies_coupon"]
    assert coupon.duration == 12.1
    assert "expected total 90.00" in coupon.detail_text
    assert results["test_logout"].details == []


def test_banner_line_ends_a_block():
    text = (
        "2026-01-01 10:00:00 [FAIL] test_a (1.0s)\n  boom\n"
        "2026-01-01 10:00:01 [INFO] banner\n  orphan indented line\n"
    )
    results = parse_log(text)
    assert results[0].details == ["boom"]


def test_skip_without_duration():
    results = parse_log("2026-01-01 10:00:00 [SKIP] test_x\n")
    assert results[0].status == "SKIP" and results[0].duration is None and not results[0].failed


def test_empty_or_garbage_input_returns_empty_list():
    assert parse_log("") == []
    assert parse_log("not a log at all\njust text") == []


def test_signature_normalises_numbers_urls_and_quotes():
    a = parse_log("2026-01-01 10:00:00 [FAIL] t1\n  HTTPError: 503 from https://x.example/a\n")[0]
    b = parse_log("2026-01-01 10:00:00 [FAIL] t2\n  HTTPError: 503 from https://x.example/b\n")[0]
    c = parse_log("2026-01-01 10:00:00 [FAIL] t3\n  HTTPError: 404 from https://x.example/b\n")[0]
    assert signature(a) == signature(b)
    assert signature(a) == signature(c)  # numbers are normalised too, by design
