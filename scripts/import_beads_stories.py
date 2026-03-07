import json
import pathlib
import re
import subprocess


ROOT = pathlib.Path(r"D:\Projects_IT\TextBridge")
MD_PATH = ROOT / "docs" / "implement_plan.md"


def run(cmd):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)


def parse_json_stdout(stdout_text):
    pos_arr = stdout_text.find("[")
    pos_obj = stdout_text.find("{")
    if pos_arr == -1 and pos_obj == -1:
        return None
    if pos_arr != -1 and (pos_obj == -1 or pos_arr < pos_obj):
        return json.loads(stdout_text[pos_arr:])
    return json.loads(stdout_text[pos_obj:])


def load_issues_all():
    res = run(["bd", "list", "--json", "--limit", "0"])
    data = parse_json_stdout(res.stdout)
    return data if isinstance(data, list) else []


def parse_sprint_map(md_text):
    out = {}
    for line in md_text.splitlines():
        m = re.match(r"^\|\s*(E\d+-S\d+)\s*\|\s*(S\d+)\s*\|\s*([^|]+)\|", line)
        if m:
            out[m.group(1)] = {"sprint": m.group(2), "status": m.group(3).strip()}
    return out


def parse_stories(md_text):
    stories = []
    cur = None
    for line in md_text.splitlines():
        m = re.match(r"^\s*-\s+(E\d+-S\d+):\s*(.+?)\s*$", line)
        if m:
            if cur:
                stories.append(cur)
            sid = m.group(1)
            title = m.group(2).rstrip(".")
            cur = {
                "sid": sid,
                "title": title,
                "ac": "",
                "gate": "",
                "evidence": "",
                "owner": "",
                "epic": sid.split("-")[0],
            }
            continue

        if cur is not None:
            if re.match(r"^\s*###\s+", line) or re.match(r"^\s*##\s+", line):
                stories.append(cur)
                cur = None
                continue

            m_ac = re.match(r"^\s*-\s+AC:\s*(.+)$", line)
            if m_ac:
                cur["ac"] = m_ac.group(1).strip()
                continue

            m_gate = re.match(r"^\s*-\s+Gate/Risk:\s*(.+)$", line)
            if m_gate:
                cur["gate"] = m_gate.group(1).strip()
                continue

            m_evidence = re.match(r"^\s*-\s+Evidence:\s*(.+)$", line)
            if m_evidence:
                cur["evidence"] = m_evidence.group(1).strip()
                continue

            m_owner = re.match(r"^\s*-\s+Owner / QA Owner / SP:\s*(.+)$", line)
            if m_owner:
                cur["owner"] = m_owner.group(1).strip()
                continue

    if cur:
        stories.append(cur)

    uniq = {}
    for s in stories:
        if re.fullmatch(r"E\d+-S\d+", s["sid"]):
            uniq[s["sid"]] = s

    return [
        uniq[k]
        for k in sorted(
            uniq.keys(), key=lambda x: (int(x[1 : x.index("-")]), int(x.split("S")[1]))
        )
    ]


def parse_dependency_matrix(md_text):
    in_matrix = False
    deps = []
    for line in md_text.splitlines():
        if line.strip().startswith("| Story ID | blocked_by |"):
            in_matrix = True
            continue

        if in_matrix:
            if not line.strip().startswith("|"):
                if deps:
                    break
                continue

            if ":--" in line:
                continue

            parts = [p.strip() for p in line.strip().strip("|").split("|")]
            if len(parts) < 3:
                continue

            sid = parts[0]
            blocked = parts[1]

            if not re.fullmatch(r"E\d+-S\d+", sid):
                continue

            if blocked in ("-", "None", ""):
                continue

            for blocker in [x.strip() for x in blocked.split(",") if x.strip()]:
                if re.fullmatch(r"E\d+-S\d+", blocker):
                    deps.append((sid, blocker))

    return deps


def main():
    md_text = MD_PATH.read_text(encoding="utf-8")
    sprint_map = parse_sprint_map(md_text)
    stories = parse_stories(md_text)

    issues = load_issues_all()
    by_ext = {i.get("external_ref"): i for i in issues if i.get("external_ref")}
    epic_map = {
        ext: item["id"]
        for ext, item in by_ext.items()
        if re.fullmatch(r"E\d+", ext or "")
    }

    created = []
    skipped = []
    failed = []

    for s in stories:
        sid = s["sid"]
        if sid in by_ext:
            skipped.append(sid)
            continue

        parent = epic_map.get(s["epic"])
        if not parent:
            failed.append((sid, "missing_parent"))
            continue

        sprint = sprint_map.get(sid, {}).get("sprint", "")
        labels = ["story", s["epic"]]
        if sprint:
            labels.append(sprint)

        desc_parts = []
        if s["ac"]:
            desc_parts.append("AC: " + s["ac"])
        if s["gate"]:
            desc_parts.append("Gate/Risk: " + s["gate"])
        if s["evidence"]:
            desc_parts.append("Evidence: " + s["evidence"])
        if s["owner"]:
            desc_parts.append("Owner/QA/SP: " + s["owner"])
        if sprint:
            desc_parts.append("Target sprint: " + sprint)

        title = sid + ": " + s["title"]
        description = " | ".join(desc_parts) if desc_parts else "Story imported from implement_plan.md"

        cmd = [
            "bd",
            "create",
            title,
            "--type",
            "task",
            "--priority",
            "2",
            "--parent",
            parent,
            "--external-ref",
            sid,
            "--labels",
            ",".join(labels),
            "--description",
            description,
            "--json",
        ]
        res = run(cmd)
        if res.returncode == 0:
            created_json = parse_json_stdout(res.stdout)
            created_id = created_json.get("id") if isinstance(created_json, dict) else "(created)"
            created.append((sid, created_id))
        else:
            failed.append((sid, (res.stderr or res.stdout).strip()[:180]))

    issues2 = load_issues_all()
    id_by_ext = {
        i.get("external_ref"): i.get("id")
        for i in issues2
        if i.get("external_ref") and i.get("id")
    }

    deps = parse_dependency_matrix(md_text)
    deps_added = 0
    deps_existing = 0
    deps_failed = []

    for child_ext, parent_ext in deps:
        child_id = id_by_ext.get(child_ext)
        parent_id = id_by_ext.get(parent_ext)
        if not child_id or not parent_id:
            deps_failed.append((child_ext, parent_ext, "missing_id"))
            continue

        res = run(["bd", "dep", "add", child_id, parent_id])
        text = ((res.stdout or "") + (res.stderr or "")).lower()
        if res.returncode == 0:
            deps_added += 1
        elif "already exists" in text or "duplicate" in text or "constraint failed" in text:
            deps_existing += 1
        else:
            deps_failed.append((child_ext, parent_ext, (res.stderr or res.stdout).strip()[:180]))

    story_ref_count = sum(
        1 for k in id_by_ext.keys() if re.fullmatch(r"E\d+-S\d+", k or "")
    )

    print(
        json.dumps(
            {
                "stories_expected": len(stories),
                "stories_created": len(created),
                "stories_skipped_existing": len(skipped),
                "stories_failed": len(failed),
                "story_refs_now": story_ref_count,
                "deps_total": len(deps),
                "deps_added": deps_added,
                "deps_existing": deps_existing,
                "deps_failed": len(deps_failed),
                "sample_created": created[:10],
                "sample_deps_failed": deps_failed[:10],
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
