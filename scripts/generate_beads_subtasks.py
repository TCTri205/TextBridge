#!/usr/bin/env python3
"""Generate and maintain E-S-T subtasks in Beads.

Rules:
- SP 1..3 -> 2 subtasks
- SP 5 -> 3 subtasks
- SP 8 -> 4 subtasks
- SP >= 13 -> skip (story must be split first)

Each subtask gets mandatory metadata in description:
- Required Reads
- Optional Reads
- No Touch
- Required Outputs
- Verification
- Done Evidence
- Blocked By
- Unblocks
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from task_runtime_alignment import (
    default_close_gate,
    default_implementation_class,
    default_runtime_targets,
)


ROOT = Path(__file__).resolve().parents[1]
PLAN_PATH = ROOT / "docs" / "implement_plan.md"
MAP_PATH = ROOT / "docs" / "09_Execution_Governance" / "Task_Document_Source_Map_V21.md"

STORY_HEADER_RE = re.compile(r"^\s*-\s+(E\d+-S\d+):\s*(.+?)\s*$")
SPRINT_ROW_RE = re.compile(r"^\|\s*(E\d+-S\d+)\s*\|\s*(S\d+)\s*\|", re.M)
SP_LINE_RE = re.compile(r"^\s*-\s+Owner / QA Owner / SP:\s*(.+)$")
STORY_REF_RE = re.compile(r"E\d+-S\d+")


@dataclass
class Story:
    story_id: str
    title: str
    epic: str
    sp: int
    sprint: str
    gate: str
    evidence: str


@dataclass
class StoryMapRow:
    required_reads: list[str]
    optional_reads: list[str]
    required_outputs: str
    verification: str
    done_evidence: str
    no_touch: str


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def parse_json_stdout(stdout_text: str):
    pos_arr = stdout_text.find("[")
    pos_obj = stdout_text.find("{")
    if pos_arr == -1 and pos_obj == -1:
        return None
    if pos_arr != -1 and (pos_obj == -1 or pos_arr < pos_obj):
        return json.loads(stdout_text[pos_arr:])
    return json.loads(stdout_text[pos_obj:])


def split_doc_list(cell: str) -> list[str]:
    return [x.strip().strip("`") for x in cell.split(";") if x.strip()]


def is_source_doc_path(path: str) -> bool:
    p = path.strip().replace("\\", "/")
    if not p:
        return False
    if p.startswith("artifacts/"):
        return False
    return p.startswith("docs/") or p.startswith("scripts/")


def unique_keep_order(items: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        out.append(item)
    return out


def load_story_source_map() -> dict[str, StoryMapRow]:
    out: dict[str, StoryMapRow] = {}
    for line in MAP_PATH.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.startswith("|") or ":--" in line or "Story ID" in line:
            continue
        parts = [p.strip() for p in line.strip().strip("|").split("|")]
        if len(parts) < 8:
            continue
        sid = parts[0]
        if not re.fullmatch(r"E\d+-S\d+", sid):
            continue
        out[sid] = StoryMapRow(
            required_reads=split_doc_list(parts[2]),
            optional_reads=split_doc_list(parts[3]),
            required_outputs=parts[4],
            verification=parts[5],
            done_evidence=parts[6],
            no_touch=parts[7],
        )
    return out


def parse_plan_stories() -> list[Story]:
    text = PLAN_PATH.read_text(encoding="utf-8", errors="replace")
    sprint_map = {sid: sprint for sid, sprint in SPRINT_ROW_RE.findall(text)}

    stories: list[Story] = []
    current_id: str | None = None
    current_title = ""
    current_gate = ""
    current_evidence = ""
    current_sp = 0

    def flush() -> None:
        nonlocal current_id, current_title, current_gate, current_evidence, current_sp
        if not current_id:
            return
        stories.append(
            Story(
                story_id=current_id,
                title=current_title,
                epic=current_id.split("-")[0],
                sp=current_sp,
                sprint=sprint_map.get(current_id, ""),
                gate=current_gate,
                evidence=current_evidence,
            )
        )

    for line in text.splitlines():
        m = STORY_HEADER_RE.match(line)
        if m:
            flush()
            current_id = m.group(1)
            current_title = m.group(2).rstrip(".")
            current_gate = ""
            current_evidence = ""
            current_sp = 0
            continue

        if not current_id:
            continue

        g = re.match(r"^\s*-\s+Gate/Risk:\s*(.+)$", line)
        if g:
            current_gate = g.group(1).strip()
            continue

        e = re.match(r"^\s*-\s+Evidence:\s*(.+)$", line)
        if e:
            current_evidence = e.group(1).strip()
            continue

        s = SP_LINE_RE.match(line)
        if s:
            # Last slash token is SP number.
            tail = s.group(1).strip().split("/")[-1].strip().rstrip(".")
            try:
                current_sp = int(tail)
            except ValueError:
                current_sp = 0
            continue

        if re.match(r"^\s*###\s+", line) or re.match(r"^\s*##\s+", line):
            flush()
            current_id = None

    flush()
    return [s for s in stories if re.fullmatch(r"E\d+-S\d+", s.story_id)]


def expected_subtask_count(sp: int) -> int:
    if 1 <= sp <= 3:
        return 2
    if sp == 5:
        return 3
    if sp == 8:
        return 4
    return 0


def default_required_reads(epic: str) -> list[str]:
    mapping = {
        "E0": [
            "docs/implement_plan.md",
            "docs/09_Execution_Governance/Open_Questions_and_Decision_Log.md",
            "docs/09_Execution_Governance/Documentation_Templates_and_Owner_Checklists_V10.md",
        ],
        "E1": [
            "docs/implement_plan.md",
            "docs/07_Infrastructure_DevOps/Monorepo_Dependency_Matrix.md",
            "docs/00_Getting_Started/Developer_Onboarding.md",
        ],
        "E2": [
            "docs/implement_plan.md",
            "docs/03_Database_Design/Database_Schema.md",
            "docs/03_Database_Design/Database_Physical_Schema_V21.md",
            "docs/02_Architecture/Data_Flow_and_States.md",
        ],
        "E3": [
            "docs/implement_plan.md",
            "docs/04_API_Contracts/openapi.v2.1.full.yaml",
            "docs/04_API_Contracts/Schemas.md",
            "docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md",
        ],
        "E4": [
            "docs/implement_plan.md",
            "docs/05_AI_Engines/Four_Stage_Pipeline_V2.md",
            "docs/05_AI_Engines/Pipelines.md",
            "docs/08_Testing_QA/Quality_Assurance.md",
        ],
        "E5": [
            "docs/implement_plan.md",
            "docs/05_AI_Engines/Four_Stage_Pipeline_V2.md",
            "docs/02_Architecture/MVP_Hardening_Decisions.md",
            "docs/08_Testing_QA/Quality_Assurance.md",
        ],
        "E6": [
            "docs/implement_plan.md",
            "docs/06_Frontend_Design/Frontend_Interface_Contracts_V21.md",
            "docs/06_Frontend_Design/Component_Architecture.md",
            "docs/04_API_Contracts/openapi.v2.1.full.yaml",
        ],
        "E7": [
            "docs/implement_plan.md",
            "docs/07_Infrastructure_DevOps/Deployment.md",
            "docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md",
            "docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md",
        ],
        "E8": [
            "docs/implement_plan.md",
            "docs/08_Testing_QA/Quality_Assurance.md",
            "docs/09_Execution_Governance/Performance_and_Capacity_Baseline_8GB.md",
            "docs/09_Execution_Governance/RC_Evidence_Pack_Template.md",
        ],
        "E9": [
            "docs/implement_plan.md",
            "docs/09_Execution_Governance/MVP_Readiness_Assessment.md",
            "docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md",
            "docs/04_API_Contracts/V2_Migration_Notes.md",
        ],
    }
    return mapping.get(epic, ["docs/implement_plan.md"])


def pick_doc_bundle(story: Story, row: StoryMapRow | None) -> tuple[list[str], list[str], str, str, str, str]:
    required = row.required_reads[:] if row and row.required_reads else default_required_reads(story.epic)
    optional = row.optional_reads[:] if row and row.optional_reads else []

    required = [p for p in unique_keep_order(required) if is_source_doc_path(p)]
    optional = [p for p in unique_keep_order(optional) if is_source_doc_path(p)]

    if not required:
        required = default_required_reads(story.epic)
    required = required[:5]
    optional = [p for p in optional if p not in set(required)]
    outputs = row.required_outputs if row and row.required_outputs else story.evidence or "Story artifact updates"
    verification = row.verification if row and row.verification else ""
    evidence = row.done_evidence if row and row.done_evidence else story.evidence or "Story evidence linked"
    no_touch = row.no_touch if row and row.no_touch else "Files outside story scope and unrelated contracts"
    return required, optional, outputs, verification, evidence, no_touch


ROLE_DOC_HINTS = {
    "spec": (
        "implement_plan",
        "openapi",
        "schema",
        "contract",
        "gate_definitions",
        "source_map",
        "decision_log",
    ),
    "impl": (
        "database",
        "data_flow",
        "component_architecture",
        "four_stage_pipeline",
        "pipelines",
        "deployment",
        "mvp_hardening",
    ),
    "integration": (
        "quality_assurance",
        "deployment",
        "launch_rollback",
        "performance_and_capacity",
        "gate_definitions",
        "stack_risk_register",
    ),
    "verify": (
        "quality_assurance",
        "gate_definitions",
        "rc_evidence",
        "performance_and_capacity",
        "mvp_readiness",
        "launch_rollback",
        "open_questions",
    ),
}


def _doc_score(path: str, role: str) -> int:
    key = path.lower().replace("\\", "/")
    score = 0
    for hint in ROLE_DOC_HINTS.get(role, ()):
        if hint in key:
            score += 3
    if "implement_plan.md" in key:
        score += 10
    return score


ROLE_EXTRA_CANDIDATES = {
    "spec": [
        "docs/implement_plan.md",
        "docs/09_Execution_Governance/Task_Document_Source_Map_V21.md",
        "docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md",
    ],
    "impl": [
        "docs/02_Architecture/Data_Flow_and_States.md",
        "docs/05_AI_Engines/Four_Stage_Pipeline_V2.md",
        "docs/06_Frontend_Design/Component_Architecture.md",
    ],
    "integration": [
        "docs/08_Testing_QA/Quality_Assurance.md",
        "docs/07_Infrastructure_DevOps/Deployment.md",
        "docs/09_Execution_Governance/Launch_Rollback_and_Abort_Criteria.md",
    ],
    "verify": [
        "docs/08_Testing_QA/Quality_Assurance.md",
        "docs/09_Execution_Governance/Gate_Definitions_and_PassFail_Policy.md",
        "docs/09_Execution_Governance/RC_Evidence_Pack_Template.md",
    ],
}


def ranked_role_candidates(candidates: list[str], role: str) -> list[str]:
    ordered = []
    seen = set()
    for item in candidates + ROLE_EXTRA_CANDIDATES.get(role, []):
        if item not in seen and is_source_doc_path(item):
            ordered.append(item)
            seen.add(item)

    scored = []
    for idx, doc in enumerate(ordered):
        scored.append((doc, _doc_score(doc, role), idx))

    scored.sort(key=lambda x: (-x[1], x[2]))
    return [doc for doc, _, _ in scored]


def select_role_reads(
    candidates: list[str],
    role: str,
    previous_read_sets: list[list[str]],
) -> list[str]:
    ranked = ranked_role_candidates(candidates, role)
    if not ranked:
        return ["docs/implement_plan.md"]

    prev_union = set()
    for arr in previous_read_sets:
        prev_union.update(arr)

    picks: list[str] = []
    for doc in ranked:
        if len(picks) >= 5:
            break
        if doc not in picks:
            picks.append(doc)

    # Guarantee plan-level context if absent.
    if "docs/implement_plan.md" not in picks and "docs/implement_plan.md" in ranked:
        if len(picks) >= 5:
            picks[-1] = "docs/implement_plan.md"
        else:
            picks.append("docs/implement_plan.md")

    # Try to force at least one role-differentiating doc.
    if previous_read_sets and set(picks) in [set(x) for x in previous_read_sets]:
        replacement = None
        for doc in ranked:
            if doc not in picks and doc not in prev_union:
                replacement = doc
                break
        if replacement is None:
            for doc in ranked:
                if doc not in picks:
                    replacement = doc
                    break
        if replacement:
            if len(picks) >= 5:
                picks[-1] = replacement
            else:
                picks.append(replacement)

    # Keep stable order based on ranked candidates.
    order_idx = {doc: i for i, doc in enumerate(ranked)}
    picks = sorted(set(picks), key=lambda d: order_idx.get(d, 10_000))
    return picks[:5]


def default_verification_for(story: Story, role: str) -> str:
    gate = story.gate.lower()
    if role == "spec":
        return "Checklist review for AC/Gate/doc mapping"
    if role == "impl":
        return "Run focused unit/integration tests for changed components"
    if role == "integration":
        return "Run integration suite + negative/failure-path tests for story scope"

    # verify role
    checks: list[str] = []
    if "g-01" in gate or "contract" in gate:
        checks.append("python scripts/check_docs_consistency.py")
    if "g-02" in gate or "docs" in gate:
        checks.append("python scripts/verify_markdown_links.py docs")
    if "g-07" in gate or "determin" in gate:
        checks.append("Tier-1 determinism suite + manifest audit")
    if "g-10" in gate or "oom" in gate or "memory" in gate:
        checks.append("Memory pressure/OOM suite")
    if "g-11" in gate or "webhook" in gate:
        checks.append("Webhook signature + anti-replay negative suite")
    if "g-12" in gate or "redaction" in gate:
        checks.append("Log redaction scan on RC workload")
    if "g-08" in gate or "g-09" in gate or "benchmark" in gate or "capacity" in gate:
        checks.append("Benchmark + capacity protocol run")
    if not checks:
        checks.append("Run story-specific verification suite from docs/08_Testing_QA/Quality_Assurance.md")
    return "; ".join(checks)


def format_list(items: list[str]) -> str:
    if not items:
        return "- None"
    return "\n".join(f"- `{x}`" for x in items)


def build_subtask_specs(
    story: Story,
    count: int,
    required_reads: list[str],
    optional_reads: list[str],
    no_touch: str,
    required_outputs: str,
    verification: str,
    done_evidence: str,
    story_blocked_by: list[str],
) -> list[dict[str, str]]:
    if count == 2:
        names = ["Spec + Task Boundary", "Implementation + Verification"]
        roles = ["spec", "verify"]
    elif count == 3:
        names = ["Spec + Contract Alignment", "Core Implementation", "Verification + Evidence"]
        roles = ["spec", "impl", "verify"]
    else:
        names = [
            "Scope + Contract Baseline",
            "Core Implementation",
            "Integration + Safety Hardening",
            "Verification + Evidence Pack",
        ]
        roles = ["spec", "impl", "integration", "verify"]

    out: list[dict[str, str]] = []
    previous_reads: list[list[str]] = []
    story_runtime_targets = default_runtime_targets(story.epic)

    for idx, name in enumerate(names, start=1):
        role = roles[idx - 1]
        ext = f"{story.story_id}-T{idx}"
        implementation_class = default_implementation_class(story.epic, role)
        if role == "impl" and implementation_class == "runtime":
            name = "Runtime Implementation"
        elif role == "integration" and implementation_class == "runtime":
            name = "Runtime Integration + Safety Hardening"
        elif role == "impl" and implementation_class == "harness":
            name = "Harness Implementation"
        title = f"{ext}: {name}"
        candidate_pool = unique_keep_order(required_reads + optional_reads + default_required_reads(story.epic))
        role_reads = select_role_reads(candidate_pool, role, previous_reads)
        optional_for_task = [p for p in optional_reads if p not in set(role_reads)][:3]
        if not optional_for_task:
            ranked = ranked_role_candidates(candidate_pool, role)
            optional_for_task = [p for p in ranked if p not in set(role_reads)][:2]

        if idx == 1:
            blocked = ", ".join(story_blocked_by) if story_blocked_by else "None"
            unblocks = f"{story.story_id}-T2" if count >= 2 else "None"
            reads = role_reads
            outputs = "Subtask scope note + implementation plan + AC->doc mapping"
            verify_cmd = default_verification_for(story, role)
            evidence = "Scope note attached in issue"
        elif idx == count:
            blocked = f"{story.story_id}-T{idx-1}"
            unblocks = "Story closure candidate"
            reads = role_reads
            outputs = required_outputs
            verify_cmd = verification.strip() or default_verification_for(story, role)
            if verify_cmd.strip().lower() == "related test suite for story ac":
                verify_cmd = default_verification_for(story, role)
            evidence = done_evidence
        else:
            blocked = f"{story.story_id}-T{idx-1}"
            unblocks = f"{story.story_id}-T{idx+1}"
            reads = role_reads
            outputs = "Implementation diff + tests for this slice"
            verify_cmd = default_verification_for(story, role)
            evidence = "Implementation evidence linked in issue"

        runtime_paths_required = story_runtime_targets if implementation_class == "runtime" else []
        allowed_paths = list(dict.fromkeys(runtime_paths_required + ["tests/", "artifacts/", ".beads/issues.jsonl"]))
        if implementation_class in {"docs", "verification", "harness"}:
            allowed_paths = ["docs/", "scripts/", "tests/", "artifacts/", ".beads/issues.jsonl"]
        close_gate = default_close_gate(implementation_class)

        description = (
            f"Story: {story.story_id} ({story.title})\n"
            f"Target Sprint: {story.sprint}\n"
            f"Gate/Risk: {story.gate or 'N/A'}\n\n"
            f"Implementation Metadata:\n"
            f"- Implementation Class: {implementation_class}\n"
            f"- Runtime Paths Required: {', '.join(runtime_paths_required) if runtime_paths_required else 'none'}\n"
            f"- Allowed Paths: {', '.join(allowed_paths)}\n"
            f"- Close Gate: {close_gate}\n\n"
            f"Required Reads:\n{format_list(reads)}\n\n"
            f"Optional Reads:\n{format_list(optional_for_task)}\n\n"
            f"No Touch:\n- {no_touch}\n\n"
            f"Required Outputs:\n- {outputs}\n\n"
            f"Verification:\n- {verify_cmd}\n\n"
            f"Done Evidence:\n- {evidence}\n\n"
            f"Blocked By:\n- {blocked}\n\n"
            f"Unblocks:\n- {unblocks}\n"
        )
        out.append({"external_ref": ext, "title": title, "description": description})
        previous_reads.append(reads)
    return out


def load_issues() -> list[dict]:
    merged: dict[str, dict] = {}

    # Live view (typically open issues)
    res = run(["bd", "list", "--json", "--limit", "0"])
    data = parse_json_stdout(res.stdout)
    if isinstance(data, list):
        for row in data:
            ref = row.get("external_ref")
            if ref:
                merged[ref] = row

    # Full local source of truth (includes closed issues)
    issues_jsonl = ROOT / ".beads" / "issues.jsonl"
    if issues_jsonl.is_file():
        for line in issues_jsonl.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            ref = row.get("external_ref")
            if ref and ref not in merged:
                merged[ref] = row

    return list(merged.values())


def parse_story_dependency_matrix(plan_text: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    marker = "### 8.1.1 Story dependency matrix (release-critical)"
    if marker not in plan_text:
        return out
    sec = plan_text.split(marker, 1)[1].split("### 8.1.2", 1)[0]
    for line in sec.splitlines():
        if not line.startswith("|") or ":--" in line or "Story ID" in line:
            continue
        parts = [p.strip() for p in line.strip().strip("|").split("|")]
        if len(parts) < 3:
            continue
        sid = parts[0]
        if not re.fullmatch(r"E\d+-S\d+", sid):
            continue
        blocked = sorted(set(STORY_REF_RE.findall(parts[1])))
        out[sid] = blocked
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate/update Beads subtasks (E-S-T)")
    parser.add_argument("--dry-run", action="store_true", help="Preview only")
    parser.add_argument(
        "--story-filter",
        default="",
        help="Regex to filter story IDs (example: '^E[0-4]-S')",
    )
    parser.add_argument(
        "--skip-deps",
        action="store_true",
        help="Skip dependency creation (faster for first pass)",
    )
    args = parser.parse_args()

    stories = parse_plan_stories()
    map_rows = load_story_source_map()
    plan_text = PLAN_PATH.read_text(encoding="utf-8", errors="replace")
    story_deps = parse_story_dependency_matrix(plan_text)

    issues = load_issues()
    id_by_ext = {i.get("external_ref"): i.get("id") for i in issues if i.get("external_ref") and i.get("id")}

    created = 0
    updated = 0
    skipped_sp13 = 0
    dep_added = 0
    dep_existing = 0

    all_subtask_refs: list[tuple[str, str, str]] = []

    for story in stories:
        if args.story_filter and not re.search(args.story_filter, story.story_id):
            continue
        story_issue_id = id_by_ext.get(story.story_id)
        if not story_issue_id:
            continue

        count = expected_subtask_count(story.sp)
        if count == 0:
            skipped_sp13 += 1
            continue

        row = map_rows.get(story.story_id)
        required_reads, optional_reads, required_outputs, verification, done_evidence, no_touch = pick_doc_bundle(story, row)
        sub_specs = build_subtask_specs(
            story,
            count,
            required_reads,
            optional_reads,
            no_touch,
            required_outputs,
            verification,
            done_evidence,
            story_deps.get(story.story_id, []),
        )

        for spec in sub_specs:
            sid = spec["external_ref"]
            existing_issue_id = id_by_ext.get(sid)
            if existing_issue_id:
                if not args.dry_run:
                    res = run(["bd", "update", existing_issue_id, "--description", spec["description"], "--title", spec["title"]])
                    if res.returncode == 0:
                        updated += 1
                all_subtask_refs.append((story.story_id, sid, existing_issue_id))
                continue

            if args.dry_run:
                created += 1
                continue

            labels = [story.epic, story.sprint, "subtask", f"story:{story.story_id}"]
            cmd = [
                "bd",
                "create",
                spec["title"],
                "--type",
                "task",
                "--priority",
                "2",
                "--parent",
                story_issue_id,
                "--external-ref",
                sid,
                "--labels",
                ",".join(labels),
                "--description",
                spec["description"],
                "--json",
            ]
            res = run(cmd)
            if res.returncode != 0:
                continue
            payload = parse_json_stdout(res.stdout)
            issue_id = payload.get("id") if isinstance(payload, dict) else None
            if issue_id:
                id_by_ext[sid] = issue_id
                all_subtask_refs.append((story.story_id, sid, issue_id))
                created += 1

    # Dependencies: in-story sequential and story dependency boundary.
    if not args.dry_run and not args.skip_deps:
        refs_by_story: dict[str, list[tuple[str, str]]] = {}
        for story_id, ref, issue_id in all_subtask_refs:
            refs_by_story.setdefault(story_id, []).append((ref, issue_id))
        for story_id in refs_by_story:
            refs_by_story[story_id].sort(key=lambda x: int(x[0].rsplit("-T", 1)[1]))

        for story_id, items in refs_by_story.items():
            # Sequential deps inside story.
            for idx in range(1, len(items)):
                child = items[idx][1]
                blocker = items[idx - 1][1]
                res = run(["bd", "dep", "add", child, blocker])
                txt = ((res.stdout or "") + (res.stderr or "")).lower()
                if res.returncode == 0:
                    dep_added += 1
                elif "already exists" in txt or "duplicate" in txt or "constraint failed" in txt:
                    dep_existing += 1

            # Story-level blocked_by -> first subtask depends on blocker story last subtask.
            if not items:
                continue
            first_subtask_id = items[0][1]
            blockers = story_deps.get(story_id, [])
            for blocker_story in blockers:
                blocker_items = refs_by_story.get(blocker_story, [])
                if not blocker_items:
                    continue
                blocker_last_id = blocker_items[-1][1]
                res = run(["bd", "dep", "add", first_subtask_id, blocker_last_id])
                txt = ((res.stdout or "") + (res.stderr or "")).lower()
                if res.returncode == 0:
                    dep_added += 1
                elif "already exists" in txt or "duplicate" in txt or "constraint failed" in txt:
                    dep_existing += 1

    summary = {
        "stories_total": len(stories),
        "story_filter": args.story_filter,
        "subtasks_created": created,
        "subtasks_updated": updated,
        "stories_skipped_sp13_or_invalid": skipped_sp13,
        "dependencies_added": dep_added,
        "dependencies_existing": dep_existing,
        "dry_run": args.dry_run,
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
