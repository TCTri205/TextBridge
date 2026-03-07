#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path


def _list_csv(raw: str) -> list[str]:
    if not raw.strip():
        return []
    return [x.strip() for x in raw.split(",") if x.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description="Append one task entry to COMPACT_LOG.md")
    parser.add_argument("--skill-dir", required=True)
    parser.add_argument("--issue-id", required=True)
    parser.add_argument("--status", required=True, choices=["closed", "blocked"])
    parser.add_argument("--issue-type", required=True, choices=["task", "feature", "epic"])
    parser.add_argument("--objective", required=True)
    parser.add_argument("--files", default="")
    parser.add_argument("--gates", default="")
    parser.add_argument("--dependencies", default="none")
    parser.add_argument("--decisions", default="")
    parser.add_argument("--risks", default="")
    parser.add_argument("--next", default="")
    args = parser.parse_args()

    skill_dir = Path(args.skill_dir).resolve()
    log_path = skill_dir / "COMPACT_LOG.md"
    date = datetime.now().strftime("%Y-%m-%d")

    files = _list_csv(args.files)
    files_line = ", ".join(f"`{p}`" for p in files) if files else "none"

    gates = args.gates.strip() if args.gates.strip() else "none"
    decisions = args.decisions.strip() if args.decisions.strip() else "none"
    risks = args.risks.strip() if args.risks.strip() else "none"
    nxt = args.next.strip() if args.next.strip() else "none"

    entry = [
        f"## {date} - {args.issue_id} - {args.status}",
        f"- Issue type: {args.issue_type}",
        f"- Objective: {args.objective}",
        f"- Files: {files_line}.",
        f"- Gates: {gates}.",
        f"- Dependencies: {args.dependencies}.",
        f"- Decisions: {decisions}.",
        f"- Risks: {risks}.",
        f"- Next: `{nxt}`.",
        "",
    ]

    if log_path.exists():
        previous = log_path.read_text(encoding="utf-8")
        content = previous.rstrip() + "\n\n" + "\n".join(entry)
    else:
        content = "\n".join(entry)

    log_path.write_text(content, encoding="utf-8")
    print(f"Appended entry to {log_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
