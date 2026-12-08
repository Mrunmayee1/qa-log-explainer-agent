# QA Log Explainer Agent

A small Python tool that reads a raw test-run log and produces a triage-ready report: failures are grouped by root cause, classified (product bug, test issue, environment), and explained in plain English with concrete next steps. It uses the Claude API when a key is available and falls back to a deterministic rule-based mode when it is not, so anyone can run it in seconds.

> All logs, test names, URLs and emails in this repository are synthetic examples. No employer or client data is included.

## Why this exists

After a regression run, a QA engineer often faces dozens of red tests and has to work out which are real defects, which are flaky tests, and which are one outage showing up many times. This tool automates the first pass of that triage so the human can spend time on judgement instead of log-reading.

## How it works

```
log file -> parser -> group by failure signature -> explainer -> Markdown / JSON report
                                                      |
                                    Claude (if API key)  or  rule-based demo mode
```

1. **Parse**: turns the log into structured results (name, status, duration, detail lines).
2. **Group**: normalises numbers, URLs, IDs and quoted strings so repeats of one root failure become one group. Each group is explained once, which keeps API calls and cost down.
3. **Explain**: either Claude or the rule-based classifier returns the same structured answer: category, triage bucket, confidence, summary, likely cause, next steps.
4. **Report**: Markdown for humans, or `--json` for pipelines.

### Design choices

- **Demo mode by default.** No key, no network, same output shape. Useful for reviewers, CI, and offline work.
- **Never crash on a bad model response.** If the API call fails or returns invalid JSON, that group falls back to the rule-based answer and is labelled `demo-fallback` in the report.
- **Output is validated.** Categories, triage values and confidence must come from fixed lists; anything else is downgraded to `unknown` / `needs_investigation` / `low`.
- **Redaction before sending.** Emails, IPs, bearer tokens, API keys and `password=` style pairs are masked before any text goes to the API. This is a safety net, not a guarantee; review real logs before sending them anywhere.
- **Log text is treated as data.** It is wrapped in tags and the system prompt tells the model not to follow instructions found inside it.
- **Honest about uncertainty.** The prompt tells the model to say when the log is insufficient and to prefer `needs_investigation` over guessing.

## Quick start

```bash
git clone https://github.com/Mrunmayee1/qa-log-explainer-agent.git
cd qa-log-explainer-agent
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

# Demo mode (no API key needed)
python -m qa_log_explainer sample_logs/checkout_run.log

# Real Claude explanations
export ANTHROPIC_API_KEY=your-key-here               # Windows: set ANTHROPIC_API_KEY=your-key-here
python -m qa_log_explainer sample_logs/checkout_run.log

# Other options
python -m qa_log_explainer sample_logs/checkout_run.log --json
python -m qa_log_explainer sample_logs/checkout_run.log -o report.md
python -m qa_log_explainer sample_logs/checkout_run.log --demo      # force demo mode
python -m qa_log_explainer sample_logs/checkout_run.log --model <model-name>
```

See [`examples/sample_report.md`](examples/sample_report.md) for a full demo-mode report.

## Expected log format

```
2026-03-12 10:00:31 [FAIL] test_checkout_applies_coupon (12.1s)
  AssertionError: expected total 90.00 but got 100.00
  at tests/checkout/test_coupon.py:42
```

Statuses: `PASS`, `FAIL`, `ERROR`, `SKIP`. Indented lines under a result are its details. Other lines (suite banners, blank lines) are ignored. Adapting the parser to another runner's format only requires changing `qa_log_explainer/parser.py`.

## Example output (demo mode, abridged)

```
- Tests: 15 total, 4 passed, 10 failed
- Distinct failure groups: 8

## 1. `assertion_mismatch` (2 tests)
Triage: product_bug | Confidence: high
Affected: test_checkout_applies_coupon, test_checkout_applies_gift_card
Next steps:
- Compare expected vs actual in the detail lines and decide which side is right.
- Check recent changes to the feature under test.
- If the new behaviour is intended, update the test; otherwise raise a defect.
```

Two `503` failures against the same service collapse into one `network_error` group, which is the kind of "one outage, many red tests" pattern this tool is meant to surface.

## Tests

```bash
python -m pytest -q
```

38 tests cover the parser, grouping signature, redaction, every classifier category, the Claude path (using a fake client, with clean JSON, fenced JSON, invalid enums, malformed output and API errors), and the CLI including no-API-key behaviour. CI runs them on every push.

## Limitations

- Demo mode is keyword rules, not understanding. It is a fallback and a baseline, not a replacement for the Claude path.
- The Claude path is covered by unit tests with a mocked client. Output quality on real, messy logs depends on the model and on how much context the log contains.
- Grouping is based on the first non-location detail line. Very different failures that happen to share a message will be merged.
- The log format is a simple generic one, not JUnit XML or pytest's native output.

## Possible next steps

- JUnit XML and pytest `--junitxml` input
- Compare against the previous run to flag newly failing vs long-standing failures
- Post the report to Slack or a ticket comment

## License

MIT
