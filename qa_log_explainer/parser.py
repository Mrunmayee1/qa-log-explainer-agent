"""Parse a plain-text test-run log into structured results.

Expected line format (one result header per test, indented detail lines after it):

    2026-03-12 10:15:30 [FAIL] test_checkout_applies_coupon (12.1s)
      AssertionError: expected total 90.00 but got 100.00
      at tests/checkout/test_coupon.py:42
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

HEADER_RE = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) "
    r"\[(?P<status>PASS|FAIL|ERROR|SKIP)\] "
    r"(?P<name>\S+)"
    r"(?: \((?P<dur>[\d.]+)s\))?\s*$"
)

FAILING = {"FAIL", "ERROR"}


@dataclass
class TestResult:
    __test__ = False  # stop pytest from trying to collect this class

    name: str
    status: str
    timestamp: str
    duration: float | None = None
    details: list[str] = field(default_factory=list)

    @property
    def failed(self) -> bool:
        return self.status in FAILING

    @property
    def detail_text(self) -> str:
        return "\n".join(self.details)


def parse_log(text: str) -> list[TestResult]:
    """Parse log text. Unrecognised non-indented lines (suite banners etc.) are ignored."""
    results: list[TestResult] = []
    current: TestResult | None = None

    for raw in text.splitlines():
        match = HEADER_RE.match(raw)
        if match:
            dur = match.group("dur")
            current = TestResult(
                name=match.group("name"),
                status=match.group("status"),
                timestamp=match.group("ts"),
                duration=float(dur) if dur else None,
            )
            results.append(current)
        elif raw[:1] in (" ", "\t") and raw.strip() and current is not None:
            current.details.append(raw.strip())
        else:
            current = None  # banner / blank line ends the current block
    return results


_NUM_RE = re.compile(r"\d+(?:\.\d+)?")
_HEX_RE = re.compile(r"\b[0-9a-f]{8,}\b", re.I)
_QUOTED_RE = re.compile(r"(['\"]).*?\1")
_URL_RE = re.compile(r"https?://\S+")


def signature(result: TestResult) -> str:
    """A normalised fingerprint so repeats of the same root failure group together."""
    first = next((d for d in result.details if not d.startswith("at ")), result.status)
    first = _URL_RE.sub("<url>", first)
    first = _QUOTED_RE.sub("<str>", first)
    first = _HEX_RE.sub("<id>", first)
    first = _NUM_RE.sub("<n>", first)
    return first.lower().strip()
