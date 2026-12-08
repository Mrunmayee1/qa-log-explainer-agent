import json
from pathlib import Path

from qa_log_explainer.cli import main
from qa_log_explainer.explainer import DemoExplainer
from qa_log_explainer.parser import parse_log
from qa_log_explainer.report import explain_all, group_failures, render_markdown

SAMPLES = Path(__file__).parent.parent / "sample_logs"


def test_identical_failures_are_grouped():
    results = parse_log((SAMPLES / "checkout_run.log").read_text())
    groups = group_failures(results)
    sizes = sorted(len(g) for g in groups)
    assert sizes[-1] == 2  # the two 503s (and the two assertion failures)
    assert sum(sizes) == 10


def test_max_groups_limits_api_calls():
    results = parse_log((SAMPLES / "checkout_run.log").read_text())
    assert len(explain_all(results, DemoExplainer(), max_groups=3)) == 3


def test_markdown_report_contents():
    results = parse_log((SAMPLES / "checkout_run.log").read_text())
    md = render_markdown(results, explain_all(results, DemoExplainer()), "checkout_run.log", "demo")
    assert "10 failed" in md and "test_api_get_inventory" in md and "Next steps" in md


def test_clean_run_reports_no_failures():
    results = parse_log((SAMPLES / "clean_run.log").read_text())
    md = render_markdown(results, explain_all(results, DemoExplainer()), "clean_run.log", "demo")
    assert "No failures found" in md


def test_cli_demo_mode_without_api_key(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert main([str(SAMPLES / "checkout_run.log")]) == 0
    out = capsys.readouterr().out
    assert "Mode:** demo" in out


def test_cli_json_output(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert main([str(SAMPLES / "checkout_run.log"), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data and {"category", "triage", "tests"} <= set(data[0])


def test_cli_missing_file_and_unparseable_log(tmp_path, capsys):
    assert main([str(tmp_path / "nope.log")]) == 2
    junk = tmp_path / "junk.log"
    junk.write_text("hello\nworld\n")
    assert main([str(junk)]) == 2
    assert "error" in capsys.readouterr().err


def test_cli_writes_output_file(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    out = tmp_path / "report.md"
    assert main([str(SAMPLES / "clean_run.log"), "-o", str(out)]) == 0
    assert out.read_text().startswith("# QA Log Explainer Report")
