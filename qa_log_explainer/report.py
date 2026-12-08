"""Group failures, explain each group once, and render a Markdown report."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict

from .explainer import Explainer, Explanation
from .parser import TestResult, signature


def group_failures(results: list[TestResult]) -> list[list[TestResult]]:
    """Group failed tests by normalised signature, biggest group first."""
    groups: dict[str, list[TestResult]] = defaultdict(list)
    for r in results:
        if r.failed:
            groups[signature(r)].append(r)
    return sorted(groups.values(), key=len, reverse=True)


def explain_all(results: list[TestResult], explainer: Explainer, max_groups: int = 20) -> list[Explanation]:
    explanations = []
    for group in group_failures(results)[:max_groups]:
        explanation = explainer.explain(group[0])
        explanation.tests = [r.name for r in group]
        explanations.append(explanation)
    return explanations


def to_dicts(explanations: list[Explanation]) -> list[dict]:
    return [asdict(e) for e in explanations]


def render_markdown(results: list[TestResult], explanations: list[Explanation], source_name: str, mode: str) -> str:
    total = len(results)
    failed = sum(r.failed for r in results)
    passed = sum(r.status == "PASS" for r in results)
    lines = [
        "# QA Log Explainer Report",
        "",
        f"- **Log:** `{source_name}`",
        f"- **Mode:** {mode}",
        f"- **Tests:** {total} total, {passed} passed, {failed} failed",
        f"- **Distinct failure groups:** {len(explanations)}",
        "",
    ]
    if not explanations:
        lines.append("No failures found. Nothing to triage.")
        return "\n".join(lines) + "\n"

    for i, e in enumerate(explanations, 1):
        label = "test" if len(e.tests) == 1 else "tests"
        lines += [
            f"## {i}. `{e.category}` ({len(e.tests)} {label})",
            "",
            f"**Triage:** {e.triage} | **Confidence:** {e.confidence} | **Source:** {e.source}",
            "",
            f"**Affected:** {', '.join(f'`{t}`' for t in e.tests)}",
            "",
            f"**What happened:** {e.summary}",
            "",
            f"**Likely cause:** {e.likely_cause}",
            "",
            "**Next steps:**",
            *[f"- {a}" for a in e.suggested_actions],
            "",
        ]
    lines.append("_Explanations are a starting point for triage, not a verdict. Verify before filing defects._")
    return "\n".join(lines) + "\n"
