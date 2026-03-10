# Agent Instructions

This project uses **bd** (beads) for issue tracking. Run `bd onboard` to get started.

## Quick Reference

```bash
bd --no-daemon ready              # Find available work
bd --no-daemon show <id>          # View issue details
bd --no-daemon update <id> --status in_progress  # Claim work
bd --no-daemon close <id>         # Complete work
bd --no-daemon sync               # Sync with git
```

- Repo policy: use `bd --no-daemon` for runtime beads operations to avoid daemon/database mismatch.
- If beads reports database staleness against JSONL, recover with `bd --no-daemon sync --import-only`.

## Git Flow (PR-only)

```bash
git checkout -b <type>/<story-or-module>
git push -u origin <type>/<story-or-module>
gh pr create --title "<title>" --body-file .github/PULL_REQUEST_TEMPLATE.md
```

- Do not push directly to `main`; use feature branches + PR.
- Keep one PR scoped to one story/module checkpoint.
- If branch protection is enabled for `main`, direct pushes to `main` are policy violations.

## Landing the Plane (Session Completion)

**When ending a work session**, complete all applicable steps below.

`git push` is mandatory only for a checkpoint session (story/module completion) or when explicitly requested.

**MANDATORY WORKFLOW:**

1. **File issues for remaining work** - Create issues for anything that needs follow-up
2. **Run quality gates** (if code changed) - Tests, linters, builds
3. **Update issue status** - Close finished work, update in-progress items
4. **PUSH TO REMOTE** - Mandatory for checkpoint sessions:
   ```bash
   git pull --rebase
   bd --no-daemon sync
   git push
   git status  # MUST show "up to date with origin"
   ```
5. **Clean up** - Clear stashes, prune remote branches
6. **Verify** - For checkpoint sessions, all changes committed AND pushed
7. **Hand off** - Provide context for next session

**CRITICAL RULES:**
- Commit per completed leaf task/subtask when scope is isolated; still use story/module checkpoint cadence for PR closure and mandatory push flow
- For non-checkpoint leaf-task commits, do not mix broad `.beads/issues.jsonl` sync churn into the task commit; unstage it unless the task explicitly changes backlog state
- For non-checkpoint sessions, handoff must clearly state `git-deferred (checkpoint not reached)`
- For checkpoint sessions, do not stop before successful `git push`
- NEVER say "ready to push when you are" for checkpoint sessions - execute push flow directly
- If checkpoint push fails, resolve and retry until it succeeds

## Runtime Alignment Rules

- Do not close a beads task titled `Implementation`, `Core Implementation`, or `Integration` unless the diff touches runtime-owned paths such as `apps/`, `services/`, `packages/`, or `infra/`.
- Changes limited to `docs/`, `scripts/`, `tests/`, `artifacts/`, or `.beads/issues.jsonl` count as docs, harness, or evidence work unless the task explicitly declares a harness-only implementation class.
- If a runtime story does not yet have runtime substrate paths, create or depend on a bootstrap task instead of silently completing the implementation task with harness-only changes.
