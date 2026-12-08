"""Rule-based failure classification. Powers demo mode and acts as the safety fallback."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .parser import TestResult


@dataclass(frozen=True)
class Rule:
    category: str
    pattern: re.Pattern[str]
    triage: str  # product_bug | test_issue | environment | needs_investigation
    summary: str
    likely_cause: str
    actions: tuple[str, ...]


def _r(p: str) -> re.Pattern[str]:
    return re.compile(p, re.I)


# Order matters: more specific rules come before generic ones.
RULES: tuple[Rule, ...] = (
    Rule(
        "element_not_found",
        _r(r"NoSuchElement|element not found|waiting for selector|unable to locate|StaleElementReference"),
        "test_issue",
        "The test could not find a UI element it expected on the page.",
        "A selector changed, the page was not fully loaded, or the element is rendered conditionally.",
        (
            "Open the page manually and confirm the selector still matches.",
            "Replace fixed waits with an explicit wait for the element or a stable state.",
            "Check recent UI changes in the area under test.",
        ),
    ),
    Rule(
        "auth_failure",
        _r(r"\b401\b|\b403\b|unauthori[sz]ed|forbidden|token expired|invalid credentials|authentication failed"),
        "environment",
        "The request was rejected for authentication or permission reasons.",
        "An expired token, a rotated credential, or a test account missing the required role.",
        (
            "Confirm the test account and its permissions exist in this environment.",
            "Check whether the token/credential was rotated or has a short expiry.",
            "Re-run one failing test in isolation to rule out shared-session issues.",
        ),
    ),
    Rule(
        "db_error",
        _r(r"deadlock|OperationalError|SQLSTATE|too many connections|(refused|unreachable).*(5432|3306|27017)|(5432|3306|27017).*(refused|unreachable)"),
        "environment",
        "A database operation failed or the database was unreachable.",
        "The database was down, saturated, or locked by a concurrent test.",
        (
            "Check database health and connection-pool limits for the test environment.",
            "Look for tests that run in parallel against the same rows or tables.",
            "Re-run after confirming the database is healthy.",
        ),
    ),
    Rule(
        "network_error",
        _r(r"ConnectionError|ECONNRESET|ECONNREFUSED|connection refused|name or service not known|\b50[234]\b|bad gateway|service unavailable|gateway timeout"),
        "environment",
        "A network call to a dependency failed.",
        "The target service was down, restarting, or unreachable from the test runner.",
        (
            "Check the status of the dependent service at the time of the run.",
            "Look for other failures at the same timestamps; they likely share a cause.",
            "Re-run; if it passes, log it as a flaky environment event rather than a product bug.",
        ),
    ),
    Rule(
        "timeout",
        _r(r"timed? ?out|TimeoutError|deadline exceeded"),
        "needs_investigation",
        "An operation exceeded its time limit.",
        "A slow dependency, an overloaded environment, or a limit that is too tight for this step.",
        (
            "Compare the duration with previous passing runs of the same test.",
            "Check environment load and slow-endpoint logs for the same window.",
            "Only raise the timeout after confirming the slowness is expected.",
        ),
    ),
    Rule(
        "test_data",
        _r(r"duplicate key|already exists|fixture .* not found|no such (user|record)|IntegrityError|unique constraint"),
        "test_issue",
        "The test failed because of the state of its test data.",
        "Data left over from an earlier run, or a fixture the test assumed already existed.",
        (
            "Check whether the test cleans up after itself.",
            "Use unique generated data per run instead of fixed identifiers.",
            "Reset the test data set and re-run.",
        ),
    ),
    Rule(
        "assertion_mismatch",
        _r(r"AssertionError|\bassert\b|expected .{0,60}(but )?(got|was|received|actual)|does not match"),
        "product_bug",
        "The application returned a value different from what the test expected.",
        "Either a genuine behaviour regression or an outdated expectation in the test.",
        (
            "Compare expected vs actual in the detail lines and decide which side is right.",
            "Check recent changes to the feature under test.",
            "If the new behaviour is intended, update the test; otherwise raise a defect.",
        ),
    ),
    Rule(
        "environment_config",
        _r(r"ModuleNotFoundError|ImportError|command not found|missing (env|environment)|KeyError: '[A-Z_]+'|permission denied|FileNotFoundError"),
        "environment",
        "The test run was missing configuration, a dependency, or a file.",
        "The runner environment is not set up the way the test expects.",
        (
            "Compare the runner's installed packages and env vars with a known-good run.",
            "Check whether a recent pipeline or image change altered the setup.",
        ),
    ),
)

UNKNOWN = Rule(
    "unknown",
    _r(r"$^"),
    "needs_investigation",
    "The failure did not match any known pattern.",
    "Not enough information in the log to say.",
    (
        "Read the full stack trace and the lines logged just before the failure.",
        "Re-run the test alone to see whether it is reproducible.",
    ),
)

CATEGORIES = tuple(r.category for r in RULES) + ("unknown",)
TRIAGE_VALUES = ("product_bug", "test_issue", "environment", "needs_investigation")


def classify(result: TestResult) -> tuple[Rule, str]:
    """Return (rule, confidence). Confidence is 'high' for a single clean match."""
    text = f"{result.name}\n{result.detail_text}"
    matches = [rule for rule in RULES if rule.pattern.search(text)]
    if not matches:
        return UNKNOWN, "low"
    return matches[0], "high" if len(matches) == 1 else "medium"
