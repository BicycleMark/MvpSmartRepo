# CLAUDE.md — SmartRepo Rules (GitHub Edition)

This file is the rules engine for your SmartRepo. Claude Code reads it at the start of every session and enforces the conventions below. Customize sections marked with `[YOUR PROJECT]` to match your project.

## Project Overview

**[YOUR PROJECT]** — [One-sentence description of what your project does.]

**Platform:** GitHub
**CLI:** `gh` (GitHub CLI)

---

## Template Enforcement

GitHub auto-fills templates from `.github/ISSUE_TEMPLATE/` and `.github/pull_request_template.md`. Always populate every field — never leave placeholders.

**Issue requirements:**
- Estimate label (REQUIRED for velocity tracking) — use `estimate:Xh` labels (e.g., `estimate:4h`)
- `## Summary` starting with a verb
- `## Acceptance Criteria` with checkboxes
- `## References` section
- `section:*` label for milestone grouping (e.g., `section:auth`, `section:ui`)
- **NO assignee** — issues are created unassigned (available for anyone to claim)

**PR requirements:**
- `## Summary` (1-2 sentences)
- `## Closes` — each issue MUST use `Closes #XX` keyword (bare `#XX` will NOT auto-close on merge)
- `## Milestone` — REQUIRED. Derive from the issues being closed
- `## Changes` with file list
- `## Testing` with checkboxes

---

## Assignment Rules

| Scenario | Action |
|----------|--------|
| Creating new issues | Leave unassigned |
| User says "start #N" or "work on #N" | Assign issue to user |
| User closes an issue | Prompt for time, then close |

---

## Time Tracking Enforcement

**Always prompt for time logging when closing issues.**

GitHub has no native time tracking. Use comments to log time:

When an issue is closed:
1. Ask: "Log time on #[N]? Estimate was [X]h."
2. If user provides time: `gh issue comment [N] -b "/spend [time]"` (parsed by sync script)
3. Never close without asking — this enables velocity tracking.

**Estimate convention:** Add `estimate:Xh` label when creating issues.
**Spend convention:** Add `/spend Xh` comment when closing issues.

---

## Milestone Documentation

Each milestone has a **dashboard** (the GitHub milestone description) and optionally a **design doc** in the repo (`docs/designs/milestone-X.X.md`).

Dashboards are updated automatically by `tools/milestone-sync/sync.py`. The script only modifies content between `<!-- AUTO:...:start/end -->` markers — everything else is safe to edit.

**Automated sections:** velocity stats, progress hours, focus table, issue tables
**Manual sections:** description, exit criteria, goals, deferred items

---

## Workflow Operations

| Say | Action |
|-----|--------|
| "create issue for Milestone X: [title]" | Create issue from template with estimate label |
| "start #N" | Assign to user: `gh issue edit N --add-assignee @me` |
| "close #N" | Prompt for time, then: `gh issue close N` |
| "sync Milestone X" | Run sync script or manually update dashboard |
| "create PR for Section X in Milestone Y" | Create PR with `Closes #XX` keywords |
| "project status" | Show milestone progress report |
| "check open issues" | Audit for missing estimates, sections, labels |

---

## Project Status Queries

When asked for "project status" or similar, query GitHub and report:

1. For each milestone: Open | Closed | Total issues | Estimated hours | Remaining hours
2. Show totals and overall % complete
3. Include hours summary: Completed | Remaining | Total hours with % progress

---

## Label Setup

Create these labels in your GitHub repo for the SmartRepo system:

**Estimate labels** (used for velocity tracking):
- `estimate:1h`, `estimate:2h`, `estimate:4h`, `estimate:8h`, `estimate:16h`

**Section labels** (used for milestone grouping):
- `section:*` — Create as needed (e.g., `section:auth`, `section:ui`, `section:api`)

```bash
# Quick setup via gh CLI
for h in 1 2 4 8 16; do
  gh label create "estimate:${h}h" --color "0E8A16" --description "Estimated ${h} hours"
done
```

---

## [YOUR PROJECT] — Technical Decisions

_Add your project-specific sections below. Examples:_

```markdown
## Tech Stack
| Layer | Technology |
|-------|------------|
| Language | ... |
| Framework | ... |
| Database | ... |
| Testing | ... |

## Code Conventions
- ...

## Common Commands
- Build: `...`
- Test: `...`
- Run: `...`
```
