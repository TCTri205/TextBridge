---
name: textbridge-beads-executor
description: Use this to execute exactly one TextBridge beads task end-to-end with strict single-task WIP, dependency discipline, sprint-order prioritization, and compact session memory.
---

## Use this when

- You need to complete exactly one TextBridge beads task in a single execution run.
- You want autonomous execution until terminal state (`closed` or explicit `blocked`).
- You need low-token memory continuity across sessions.

## Skill layout (all relative to this folder)

- `SKILL.md`: execution contract.
- `COMPACT_HEAD.json`: always-read compact startup state.
- `COMPACT_LOG.md`: append-only detailed history.
- `COMPACT.md`: compatibility note.
- `schemas/compact_head.schema.json`: schema and limits.
- `scripts/bootstrap_context.py`: startup context loader.
- `scripts/append_task.py`: append one task outcome.
- `scripts/refresh_head.py`: rebuild compact head from log.
- `scripts/validate_memory.py`: schema and budget checks.
- `scripts/normalize_open_task_descriptions.py`: normalize task templates with dry-run and diff preview.

## Session bootstrap (must-run)

- Read in order:
  1. `SKILL.md`
  2. `COMPACT_HEAD.json`
- Do not read full `COMPACT_LOG.md` by default.
- Read `COMPACT_LOG.md` only when:
  - issue is blocked and blocker history is needed
  - repeated validation failures need prior strategy
  - user asks for audit/history detail

Preferred command:

```bash
python .opencode/skill/textbridge-beads-executor/scripts/bootstrap_context.py --skill-dir .opencode/skill/textbridge-beads-executor
```

## Project-specific execution rules (TextBridge)

- Actionable unit is one leaf `task` (not epic).
- Keep exactly one `in_progress` task at a time.
- Priority order is sprint-first unless user overrides:
  - S0 before S1+
  - within sprint: priority (P0..P4), then dependency-unblocked tasks
- Prefer governance/foundation sequencing from `docs/implement_plan.md`.

## Git commit cadence (story-level checkpoint)

- Default cadence: do not commit for each small subtask (`E*-S*-T*`).
- Commit/push only at story checkpoint (`E*-S*`) when all are true:
  - all leaf subtasks for the story are `closed`
  - story-level required verification gates pass
  - story done evidence is attached/referenced
- Keep commits scoped to one story/module; do not mix multiple stories in one commit.
- If a session ends before checkpoint, handoff as `beads-complete / git-deferred (checkpoint not reached)`.
- Exception path: emergency hotfix commit is allowed only when explicitly requested by user.
- When branch-protection evidence is required, collect reproducible evidence from hosting rules/protection APIs (for example `gh api`) and attach in issue comments.

## Environment preflight (must-pass before execution)

- Ensure `bd` is available and operational:

```bash
bd onboard
```

- Ensure compact memory files exist and are valid:

```bash
python .opencode/skill/textbridge-beads-executor/scripts/validate_memory.py --skill-dir .opencode/skill/textbridge-beads-executor
```

- Ensure required execution commands exist in environment (at minimum: `bd`, `python`; plus task-specific validators before use).

- Optional backlog hygiene preflight (recommended before starting a new sprint batch):

```bash
python scripts/normalize_open_task_descriptions.py --status open --dry-run --show-diff --limit-diffs 20
bd lint --type task --status open
```

- Historical hygiene mode (run only when explicitly requested, not in default single-task flow):

```bash
python scripts/normalize_open_task_descriptions.py --status closed --dry-run --show-diff --limit-diffs 20
python scripts/normalize_open_task_descriptions.py --status closed
```

- Ensure sprint mix metadata is healthy (must-have vs stretch by sprint):

```bash
python scripts/audit_sprint_mix.py --strict
```

- Optional sprint planning threshold check (quality-first default guidance):

```bash
python scripts/audit_sprint_mix.py --strict --max-must-have-sp 16 --max-stretch-sp 4
```

- Recommended threshold profiles:
  - `solo-ideal`: aspirational planning target (`must-have<=16`, `stretch<=4`)
  - `solo-tight`: near-term tightening target (`must-have<=18`, `stretch<=13`)
  - `solo-current`: current-plan acceptance guardrail (`must-have<=23`, `stretch<=18`)

```bash
python scripts/audit_sprint_mix.py --strict --profile solo-current
python scripts/audit_sprint_mix.py --strict --profile solo-ideal
```

## Single-WIP normalization protocol

- If more than one task is `in_progress`:
  - keep selected active task
  - move other `in_progress` tasks to `open`
  - record normalization decision in session notes
- Do not run bulk backlog rewrites (`--status all` or `--status closed`) inside default single-task execution unless user explicitly asks.

## Task selection protocol

1. If user provides an issue id, use it.
2. Else if exactly one task is already `in_progress`, continue that task.
3. Else select from ready tasks only:

```bash
python .opencode/skill/textbridge-beads-executor/scripts/select_leaf_task.py --json
```

Selection contract:

- Selected issue must be a leaf subtask only (`issue_type=task`, label `subtask`, external ref `E*-S*-T*`).
- If no leaf subtask is ready, do not execute parent story task directly; report `NO_LEAF_SUBTASK_READY` and create/fix prerequisite subtasks.

4. Before claiming/continuing, run:

```bash
bd show <id>
```

5. Resolve `story_id` from issue external ref (for example `TextBridge-urf.3.4` -> `E2-S4`) and load document source map:

```bash
Read docs/09_Execution_Governance/Task_Document_Source_Map_V21.md
```

6. Apply source-map rules before implementation:
   - read only `required_reads` before first draft
   - use `optional_reads` only with blocker reason
   - keep total pre-draft reads within the read budget

7. Verify dependency status from `depends_on` and `blocks` edges.
8. Confirm selected task remains within sprint delivery discipline:
   - story has exactly one sprint label (`S*`)
   - story has exactly one delivery class label (`must-have` or `stretch`)
   - if `must-have` sprint is overloaded per audit output, prioritize earliest blocking must-have first and defer stretch
    - for planning/report automation, use JSON output when needed:

```bash
python scripts/audit_sprint_mix.py --json
```

9. If story label metadata is malformed (multiple sprint labels or missing delivery class), stop execution and fix planning metadata before implementation.

## Dependency and blocked protocol

- Never implement blocked tasks.
- If selected task is blocked:
  - keep issue status as `open`
  - set operational state and labels/comments:

```bash
bd set-state <id> flow=blocked --reason "Blocked by <dependency-id>: <reason>"
bd label add <id> blocked
bd comments add <id> "Blocked by <dependency-id>. Evidence: <command/output summary>. Fallback: <next-id>."
```

  - mark/report explicit blocker chain
  - fallback to next ready task in same or earliest sprint
- Never bypass dependencies by force-closing parent issues.

## Scope lock

- Build contract from `bd show <id>`:
  - acceptance criteria
  - in-scope artifacts
  - explicit non-goals
- Align scope with source-map row (`required_outputs`, `verification`, `done_evidence`, `no_touch`).
- Re-check scope before closure.
- Reject opportunistic refactors unless needed for acceptance.

## Validation strategy matrix

- `code_task`:
  - run user-requested gates first
  - if unspecified, run project test/lint/build gates for touched scope
- `docs_or_governance_task`:
  - run available deterministic checks (link, schema, consistency checks)
  - if no runnable command exists, provide deterministic evidence checklist
- `coordination_task`:
  - provide dependency and progress evidence; do not invent code gates
- Skip only when command is unavailable or irrelevant; each skip must include reason and compensating evidence.

## Single-issue workflow

1. Preflight
   - `bd onboard` (new environment)
   - validate compact memory files
   - inspect active context (`bd list --status in_progress --type task`)
   - select one task via protocol above
   - `bd show <id>`, source-map lookup, and dependency check
2. Claim/continue
   - If not already `in_progress`: `bd update <id> --status in_progress`
3. Implement
   - minimal, issue-scoped diff
4. Validate
     - run applicable gates/evidence and rerun until pass
     - for template hygiene on the selected task, run:

```bash
bd lint <id>
```

     - run sprint mix audit when story metadata changes:

```bash
python scripts/audit_sprint_mix.py --strict
```
5. Terminal state
    - `bd close <id>` when acceptance is met
    - if blocked, keep status `open`, set `flow=blocked`, add label/comment evidence, then fallback
6. Sync/report
   - run `bd sync` (mandatory in both modes)
   - if unavailable or failed, report precise deferral reason and do not claim fully complete session
7. Persist memory (mandatory)
   - append task to `COMPACT_LOG.md`
   - refresh `COMPACT_HEAD.json`
   - validate memory schema and budget
8. Land the plane (conditional)
    - create follow-up issues for remaining work
    - verify `.beads/issues.jsonl` is updated and non-empty
    - cleanup temporary local artifacts when applicable
    - if repository is a git repo and a story-level checkpoint was reached, run project-level landing workflow (pull/rebase, `bd sync`, push, verify up-to-date)
    - if repository is a git repo but checkpoint is not reached, skip commit/push and mark `git-deferred (checkpoint not reached)`
    - if repository is not a git repo, explicitly mark handoff as `beads-complete / git-deferred (not-applicable)`

## Compact persistence commands

```bash
python .opencode/skill/textbridge-beads-executor/scripts/append_task.py --skill-dir .opencode/skill/textbridge-beads-executor --issue-id TextBridge-urf.1.1 --status closed --issue-type task --objective "Scope lock and non-goal lock completed" --gates "evidence-checklist:pass" --files "docs/implement_plan.md" --decisions "Single-WIP preserved" --next "TextBridge-urf.1.2"
python .opencode/skill/textbridge-beads-executor/scripts/refresh_head.py --skill-dir .opencode/skill/textbridge-beads-executor
python .opencode/skill/textbridge-beads-executor/scripts/validate_memory.py --skill-dir .opencode/skill/textbridge-beads-executor
```

## Safety rules

- Never expose secrets from config/env.
- Never weaken security/policy checks just to pass gates.
- Treat `.beads/export-state/*.json` as volatile sync metadata; avoid normal commits unless explicitly in issue scope.

## Completion checklist

- Exactly one task remained `in_progress` during execution.
- Acceptance criteria satisfied with evidence.
- Required gates/evidence completed.
- Selected task passes template lint (`bd lint <id>`) or has explicit recorded exception.
- Source map applied (`required_reads`, `required_outputs`, `verification`, `no_touch`).
- Sprint metadata remains valid (`S*` + `must-have/stretch`) and sprint mix audit passes.
- Terminal state reached (`closed` or explicit `blocked` operational state with status `open`).
- `bd sync` executed successfully; if not, session is marked deferred (not fully complete).
- `COMPACT_LOG.md` updated.
- `COMPACT_HEAD.json` refreshed and validated.
- Follow-up issues created for unfinished work.
- Session cleanup steps completed.
- Final handoff includes scope audit, validation result, and residual risks.
