#!/usr/bin/env python3
import argparse
import difflib
import json
import re
import subprocess


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def split_cell_list(cell):
    return [x.strip().strip("`") for x in cell.split(";") if x.strip()]


def load_source_map(path):
    rows = {}
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            if not line.startswith("|") or ":--" in line or "Story ID" in line:
                continue
            parts = [p.strip() for p in line.strip().strip("|").split("|")]
            if len(parts) < 8:
                continue
            sid = parts[0]
            if not re.fullmatch(r"E\d+-S\d+", sid):
                continue
            rows[sid] = {
                "required": split_cell_list(parts[2]),
                "optional": split_cell_list(parts[3]),
            }
    return rows


DEFAULT_REQUIRED = {
    "E0": [
        "docs/implement_plan.md",
        "docs/09_Execution_Governance/Open_Questions_and_Decision_Log.md",
    ],
    "E1": [
        "docs/07_Infrastructure_DevOps/Monorepo_Dependency_Matrix.md",
        "docs/00_Getting_Started/Developer_Onboarding.md",
        "docs/implement_plan.md",
    ],
    "E2": [
        "docs/03_Database_Design/Database_Schema.md",
        "docs/03_Database_Design/Database_Physical_Schema_V21.md",
        "docs/02_Architecture/Data_Flow_and_States.md",
        "docs/implement_plan.md",
    ],
    "E3": [
        "docs/04_API_Contracts/openapi.v2.1.full.yaml",
        "docs/04_API_Contracts/Schemas.md",
        "docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md",
        "docs/implement_plan.md",
    ],
    "E4": [
        "docs/05_AI_Engines/Four_Stage_Pipeline_V2.md",
        "docs/05_AI_Engines/Pipelines.md",
        "docs/08_Testing_QA/Quality_Assurance.md",
        "docs/implement_plan.md",
    ],
    "E5": [
        "docs/05_AI_Engines/Four_Stage_Pipeline_V2.md",
        "docs/02_Architecture/MVP_Hardening_Decisions.md",
        "docs/08_Testing_QA/Quality_Assurance.md",
        "docs/implement_plan.md",
    ],
    "E6": [
        "docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md",
        "docs/06_Frontend_Design/Component_Architecture.md",
        "docs/04_API_Contracts/openapi.v2.1.full.yaml",
        "docs/implement_plan.md",
    ],
    "E7": [
        "docs/07_Infrastructure_DevOps/Deployment.md",
        "docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md",
        "docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md",
        "docs/implement_plan.md",
    ],
    "E8": [
        "docs/08_Testing_QA/Quality_Assurance.md",
        "docs/09_Execution_Governance/Performance_and_Capacity_Baseline_8GB.md",
        "docs/09_Execution_Governance/RC_Evidence_Pack_Template.md",
        "docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md",
        "docs/implement_plan.md",
    ],
    "E9": [
        "docs/09_Execution_Governance/MVP_Readiness_Assessment.md",
        "docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md",
        "docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md",
        "docs/04_API_Contracts/V2_Migration_Notes.md",
        "docs/implement_plan.md",
    ],
}


def fmt_list(items):
    if not items:
        return "- None"
    return "\n".join(f"- `{x}`" for x in items[:5])


def parse_inline_story(desc):
    result = {}
    for part in desc.split(" | "):
        if ":" not in part:
            continue
        k, v = part.split(":", 1)
        result[k.strip()] = v.strip()
    return result


def ac_to_bullets(ac):
    parts = [p.strip().rstrip(".") for p in ac.split(";") if p.strip()]
    if not parts:
        return "- Hoan tat acceptance criteria cua task."
    return "\n".join(f"- {p}." for p in parts)


def build_story_desc(issue, mapping):
    old = issue.get("description") or ""
    parsed = parse_inline_story(old)
    ext = issue.get("external_ref") or ""
    epic = ext.split("-", 1)[0] if "-" in ext else ""
    req = mapping.get(ext, {}).get("required") or DEFAULT_REQUIRED.get(epic, ["docs/implement_plan.md"])
    opt = mapping.get(ext, {}).get("optional") or []

    ac = parsed.get("AC", "Hoan tat pham vi story theo implement plan")
    gate = parsed.get("Gate/Risk", "N/A")
    evidence = parsed.get("Evidence", "Story evidence linked")
    owner = parsed.get("Owner/QA/SP", "N/A")
    sprint = parsed.get("Target sprint", "N/A")

    return (
        "## Acceptance Criteria\n"
        f"{ac_to_bullets(ac)}\n\n"
        "## Gate/Risk\n"
        f"- {gate}\n\n"
        "## Evidence\n"
        f"- {evidence}\n\n"
        "## Owner/QA/SP\n"
        f"- {owner}\n\n"
        "## Target Sprint\n"
        f"- {sprint}\n\n"
        "## Required Reads\n"
        f"{fmt_list(req)}\n\n"
        "## Optional Reads\n"
        f"{fmt_list(opt)}\n"
    )


def build_subtask_desc(issue):
    old = issue.get("description") or ""
    ac = (
        "## Acceptance Criteria\n"
        "- Hoan tat `Required Outputs` trong pham vi subtask.\n"
        "- Chay `Verification` va dat yeu cau.\n"
        "- Dinh kem `Done Evidence` dung mo ta.\n\n"
    )
    return ac + old


def build_diff(old_desc, new_desc, issue_id):
    old_lines = old_desc.splitlines(keepends=True)
    new_lines = new_desc.splitlines(keepends=True)
    diff = difflib.unified_diff(
        old_lines,
        new_lines,
        fromfile=f"{issue_id}:old",
        tofile=f"{issue_id}:new",
        lineterm="",
        n=2,
    )
    return "".join(diff)


def main():
    parser = argparse.ArgumentParser(
        description="Normalize beads task descriptions with AC sections and doc bundles"
    )
    parser.add_argument(
        "--status",
        default="open",
        choices=["open", "closed", "all"],
        help="Task status scope (default: open)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without updating beads",
    )
    parser.add_argument(
        "--show-diff",
        action="store_true",
        help="Print unified diff for each changed task",
    )
    parser.add_argument(
        "--limit-diffs",
        type=int,
        default=20,
        help="Maximum number of diffs to print when --show-diff is enabled (default: 20)",
    )
    args = parser.parse_args()

    mapping = load_source_map("docs/09_Execution_Governance/Task_Document_Source_Map_V21.md")

    cmd = ["bd", "list", "--type", "task", "--limit", "0", "--json"]
    if args.status == "all":
        cmd.insert(3, "--all")
    else:
        cmd.extend(["--status", args.status])

    res = run(cmd)
    if res.returncode != 0:
        raise SystemExit((res.stderr or res.stdout).strip())

    issues = json.loads(res.stdout)

    candidates = 0
    updated = 0
    story_updated = 0
    subtask_updated = 0
    failed = []
    diff_count = 0

    for issue in issues:
        desc = issue.get("description") or ""
        if "## Acceptance Criteria" in desc:
            continue

        iid = issue["id"]
        if re.fullmatch(r"TextBridge-urf\.\d+\.\d+", iid):
            new_desc = build_story_desc(issue, mapping)
            story_updated += 1
        else:
            new_desc = build_subtask_desc(issue)
            subtask_updated += 1

        candidates += 1

        if args.show_diff and diff_count < max(args.limit_diffs, 0):
            d = build_diff(desc, new_desc, iid)
            if d:
                print(d)
                diff_count += 1

        if args.dry_run:
            continue

        r = run(["bd", "update", iid, "--description", new_desc])
        if r.returncode == 0:
            updated += 1
        else:
            failed.append({"id": iid, "error": (r.stderr or r.stdout).strip()})

    print(
        json.dumps(
            {
                "status_scope": args.status,
                "dry_run": args.dry_run,
                "tasks_scanned": len(issues),
                "tasks_needing_changes": candidates,
                "updated": updated,
                "story_updated": story_updated,
                "subtask_updated": subtask_updated,
                "diffs_printed": diff_count,
                "failed_count": len(failed),
            },
            ensure_ascii=False,
        )
    )

    if failed:
        print(json.dumps({"failed": failed[:50]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
