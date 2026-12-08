from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .explainer import get_explainer
from .parser import parse_log
from .report import explain_all, render_markdown, to_dicts


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="qa_log_explainer", description="Explain failures in a test-run log.")
    p.add_argument("logfile", type=Path, help="Path to the test-run log")
    p.add_argument("--demo", action="store_true", help="Force demo mode (no API calls)")
    p.add_argument("--model", help="Claude model name (default: env QA_EXPLAINER_MODEL or built-in)")
    p.add_argument("--json", action="store_true", help="Output JSON instead of Markdown")
    p.add_argument("--output", "-o", type=Path, help="Write the report to a file")
    p.add_argument("--max-groups", type=int, default=20, help="Max distinct failure groups to explain")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.logfile.is_file():
        print(f"error: log file not found: {args.logfile}", file=sys.stderr)
        return 2

    results = parse_log(args.logfile.read_text(encoding="utf-8", errors="replace"))
    if not results:
        print("error: no test results recognised in this log", file=sys.stderr)
        return 2

    explainer = get_explainer(force_demo=args.demo, model=args.model)
    explanations = explain_all(results, explainer, max_groups=args.max_groups)

    if args.json:
        output = json.dumps(to_dicts(explanations), indent=2)
    else:
        output = render_markdown(results, explanations, args.logfile.name, explainer.mode)

    if args.output:
        args.output.write_text(output, encoding="utf-8")
        print(f"Report written to {args.output}", file=sys.stderr)
    else:
        print(output)
    return 0
