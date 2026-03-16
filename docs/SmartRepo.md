# SmartRepo: AI-Driven Project Management in Your Git Repo

A guide to setting up a self-managing repository where Claude Code tracks estimates, calculates velocity, projects completion dates, and drives work toward done — all from conventions in `CLAUDE.md` and a handful of templates.

---

## What Is a SmartRepo?

A SmartRepo is a Git repository where the AI coding assistant (Claude Code) acts as project manager. Instead of relying on external PM tools or manual tracking, the repo itself contains all the rules, templates, and automation needed to:

- **Estimate** — Every issue gets an hour estimate on creation
- **Track** — Time spent is logged when issues close
- **Calculate** — Velocity and projected completion update automatically
- **Drive** — The assistant enforces conventions, prompts for missing data, and keeps artifacts in sync

The key insight: **CLAUDE.md is both documentation and executable policy.** Claude Code reads it at the start of every session and follows the rules exactly as written.

---

## The System at a Glance

```
CLAUDE.md (rules & conventions)
    |
    +-- Issue Template (estimate, summary, acceptance criteria)
    |       |
    |       v
    +-- Issues (atomic tasks with hour estimates)
    |       |
    |       v
    +-- PR/MR Template (Closes #XX, milestone, changes)
    |       |
    |       v
    +-- Pull/Merge Requests (close issues on merge)
    |       |
    |       v
    +-- Milestone Dashboards (progress, velocity, focus)
    |       |
    |       v
    +-- Sync Script (scheduled automation)
            |
            v
        Projected completion date
```

---

## Prerequisites

| Tool | Purpose |
|------|---------|
| [Claude Code](https://claude.com/claude-code) | AI assistant that reads CLAUDE.md |
| An issue tracker | GitLab, GitHub, or any platform with issues + milestones |
| A platform CLI | `glab` (GitLab) or `gh` (GitHub) for command-line operations |
| Python 3.x | For the optional milestone sync script |

---

## Step 1: Create CLAUDE.md

This is the brain of the system. Create `CLAUDE.md` at the repo root. Everything below goes in this file — Claude reads it at session start and treats it as binding instructions.

### 1a. Template Enforcement

Tell Claude what every issue and PR/MR must contain:

```markdown
## Template Enforcement

**Issue requirements:**
- Hour estimate as first line (REQUIRED for velocity tracking)
- `## Summary` starting with a verb
- `## Acceptance Criteria` with checkboxes
- `## References` section
- A section/category label for milestone grouping

**PR/MR requirements:**
- `## Summary` (1-2 sentences)
- `## Closes` — each issue MUST use `Closes #XX` keyword (auto-closes on merge)
- `## Milestone` — REQUIRED
- `## Changes` with file list
- `## Test Plan` with checkboxes
```

**Why this matters:** Without enforcement, issues get created without estimates, PRs merge without closing issues, and the data the velocity loop depends on never materializes.

### 1b. Assignment Rules

Prevent premature assignment and keep issues in a claimable pool:

```markdown
## Assignment Rules

| Scenario | Action |
|----------|--------|
| Creating new issues | Leave unassigned |
| User says "start #N" | Assign issue to user |
| User closes an issue | Prompt for time spent, then close |
```

### 1c. Time Tracking Enforcement

This is what makes velocity calculations possible. Without it, you have estimates but no actuals:

```markdown
## Time Tracking Enforcement

**Always prompt for time logging when closing issues.**

When an issue is closed:
1. Ask: "Log time on #[N]? Estimate was [X]h."
2. If user provides time, log it on the issue.
3. Never close without asking — this enables velocity tracking.
```

### 1d. Milestone Documentation

Define how milestones are structured:

```markdown
## Milestone Documentation

Each milestone has a **dashboard** (the milestone description on your platform)
and optionally a **design doc** in the repo (`docs/designs/milestone-X.X.md`).

Dashboards contain:
- Velocity stats (issues/day + projected completion date)
- Progress table (Done/Remaining hours from time tracking)
- Focus table (currently assigned issues)
- Issue tables grouped by section labels
```

### 1e. Workflow Quick Reference

Give Claude natural-language triggers it can act on:

```markdown
## Workflow Operations

| Say | Action |
|-----|--------|
| "create issue for Milestone X: [title]" | Create from template |
| "start #N" | Assign to user |
| "close #N" | Prompt for time, close issue |
| "sync Milestone X" | Update milestone dashboard |
| "create PR for Section X in Milestone Y" | Create section-based PR/MR |
| "project status" | Show milestone progress report |
```

---

## Step 2: Create Templates

Templates ensure every artifact has the data points the system needs. Place them where your platform auto-fills them.

### 2a. Issue Template

**GitLab:** `.gitlab/issue_templates/Default.md`
**GitHub:** `.github/ISSUE_TEMPLATE/task.md` (with front matter)

```markdown
## Summary
[Start with a verb. 1-2 sentences describing the outcome.]

## Acceptance Criteria
- [ ] [Specific, testable criterion]
- [ ] [Specific, testable criterion]
- [ ] [Specific, testable criterion]

## Implementation
[Brief notes on approach, key files to modify.]

## References
- Design doc: `docs/designs/[component].md`
- Related issues: #[N]
```

**Estimation:** On GitLab, add `/estimate [X]h` as the first line (native quick action). On GitHub, use a label convention like `estimate:4h` or a comment-based tracker.

### 2b. PR/MR Template

**GitLab:** `.gitlab/merge_request_templates/Default.md`
**GitHub:** `.github/pull_request_template.md`

```markdown
## Summary
[1-2 sentences describing what this PR delivers.]

## Closes
- Closes #XX — [Issue title]

## Type
[feature | bugfix | refactor | docs | infra]

## Milestone
[Milestone name]

## Changes
- `path/to/file`: [brief description]

## Testing
- [ ] Unit tests added/updated
- [ ] Manual testing completed
- [ ] Build passes locally

## Checklist
- [ ] All tests pass
- [ ] Follows code conventions
- [ ] Milestone set
```

**Critical:** The `Closes #XX` keyword is what auto-closes issues on merge. Both GitLab and GitHub support this natively. A bare `#XX` reference does NOT auto-close.

### 2c. Milestone Dashboard Template

Store as a reference doc (e.g., `docs/templates/milestone-dashboard.md`). This defines the structure for milestone descriptions on your platform:

```markdown
**Velocity:** [X.X] issues/day | **Projected Completion:** [Date]

---

[One-sentence description of what this milestone delivers.]

**Exit Criteria:** [How you know it's done.]

## Goals
- [ ] [User-visible outcome 1]
- [ ] [User-visible outcome 2]

## Issues

### [Section Name] ([X]h)
| # | Issue | Assignee | Hours |
|---|-------|----------|-------|
| #[N] | [Title] | @[user] | [X] |

### [Section Name] ([X]h)
| # | Issue | Assignee | Hours |
|---|-------|----------|-------|
| #[N] | [Title] | @[user] | [X] |
```

---

## Step 3: Define the Workflow Hierarchy

The system works because every artifact is connected:

```
Milestone (scope + deadline)
  +-- Section (logical grouping of related issues)
        +-- Issue (atomic task with hour estimate)
              +-- PR/MR (code that uses "Closes #XX" to auto-close issues)
```

### Sections Are the Key Abstraction

Group related issues into sections within a milestone. A section like "Authentication (8h)" might contain 3 issues. When you do the work, you create **one PR/MR** that closes all 3. This gives you:

- Cohesive code reviews (related changes reviewed together)
- Clean git history (one merge per logical unit of work)
- Easy tracking (section done = all its issues closed)

### The Velocity Loop

This is the engine that turns raw work into projections:

```
Estimate logged on issue creation
        |
Work happens (commits, PRs)
        |
Issue closed -> Claude prompts for time spent
        |
Sync script reads estimates + actuals from platform API
        |
Calculates: closed_issues / active_days = velocity
        |
Projects: remaining_hours / (velocity x hours_per_day)
        |
Updates milestone dashboard
        |
"project status" shows % complete by hours
```

**The loop only works if every issue has an estimate and every close has time logged.** That's why CLAUDE.md enforcement is essential — it prevents gaps in the data.

---

## Step 4: Set Up Milestone Sync Automation (Optional)

A script that runs on a schedule (CI cron or manually) to calculate velocity and update milestone dashboards. This is optional but turns the system from manual tracking into a self-updating dashboard.

### What It Does

1. Fetches all issues for each milestone from the platform API
2. Sums hour estimates for closed issues (done) and open issues (remaining)
3. Calculates velocity: `closed issues / active work days`
4. Projects completion: `remaining_hours / (hours_per_day x active_day_ratio)`
5. Updates milestone descriptions between marker comments (preserves manual content)

### Configuration

```yaml
# Which milestones to track
calculation_scope:
  - id: 1     # Milestone 1.0

# Velocity assumptions
projection:
  hours_per_active_day: 8       # Productive hours per work day
  active_day_ratio: 0.35        # Fraction of calendar days that are work days

# Auto-set milestone dates from data
dates:
  enabled: true
  overwrite_start: true         # start = date of first merged PR
  overwrite_due: true           # due = projected completion date
```

### AUTO Markers

The sync script only modifies content between marker pairs, leaving everything else untouched:

```markdown
<!-- AUTO:velocity:start -->
**Velocity:** 2.3 issues/day | **Projected:** April 15, 2026
<!-- AUTO:velocity:end -->

<!-- AUTO:progress:start -->
| Progress | Hours |
|----------|-------|
| Done | 42h |
| Remaining | 28h |
| **Total** | **70h** |
<!-- AUTO:progress:end -->
```

This separation means you can freely edit the milestone description — the script will only touch content inside its markers.

### Scheduling

Run the script nightly via your CI/CD platform's scheduled pipelines, a cron job, or manually when you want a refresh.

---

## Step 5: Use It

### Creating a Milestone

1. Write a design doc in the repo: `docs/designs/milestone-X.X.md`
2. Define sections with issue tables and hour estimates
3. Create the milestone on your platform
4. Tell Claude: "create issues for Milestone X"

### Daily Workflow

```
"start #45"                               -> Assigns issue to you
[do the work, commit, push]
"create PR for Section X in Milestone Y"   -> Draft PR with Closes keywords
[PR merges]                                -> Issues auto-close
"close #45"                                -> Claude asks for time spent
"project status"                           -> See updated progress
```

### Checking Health

```
"check open issues"            -> Audit for missing estimates, sections, labels
"check PR !12"                 -> Does the PR match its milestone section?
"sync Milestone 1.5"           -> Recalculate and update dashboard
```

---

## What Makes It Work

### 1. Policy as Code

There's no database, no external PM tool, no SaaS subscription. The rules live in CLAUDE.md (a text file in version control), the data lives in your platform's native issue tracker, and the automation is a single script.

### 2. Enforcement at the Point of Creation

Because CLAUDE.md is loaded at session start, Claude:
- Won't create issues without an estimate
- Always prompts for time spent on close
- Creates PRs with proper `Closes #XX` keywords
- Warns about missing milestones or section labels

This is the critical difference from a wiki page of conventions nobody reads. CLAUDE.md is read and enforced every time.

### 3. The Platform Does the Heavy Lifting

Both GitLab and GitHub already support:
- Time tracking (native or via labels/comments)
- `Closes #XX` auto-close on merge
- Milestones with descriptions
- APIs that expose all of this data

A SmartRepo doesn't replace these features — it makes sure they get used consistently.

### 4. The Sync Script Connects the Dots

One script reads the platform API and calculates what a traditional PM tool would:
- Velocity (issues/day)
- Burn rate (hours/day)
- Projected completion date
- Progress percentages

---

## Platform-Specific Notes

### GitLab

| Feature | How It Works |
|---------|-------------|
| Time estimates | `/estimate 4h` quick action in issue description |
| Time spent | `/spend 3h` quick action in issue comment |
| Auto-close | `Closes #XX` in MR description |
| CLI | `glab issue create`, `glab mr create` |
| Templates | `.gitlab/issue_templates/Default.md`, `.gitlab/merge_request_templates/Default.md` |
| Milestones | Native — descriptions support full markdown |
| API | `GET /projects/:id/issues?milestone=X` includes `time_stats` |

### GitHub

| Feature | How It Works |
|---------|-------------|
| Time estimates | No native support — use labels (`estimate:4h`) or issue body convention |
| Time spent | No native support — use comments (`/spend 3h`) parsed by sync script |
| Auto-close | `Closes #XX` in PR description (native) |
| CLI | `gh issue create`, `gh pr create` |
| Templates | `.github/ISSUE_TEMPLATE/task.md`, `.github/pull_request_template.md` |
| Milestones | Native but limited — consider GitHub Projects for richer dashboards |
| API | `GET /repos/:owner/:repo/issues` — no built-in time stats, parse from labels/comments |

### Other Platforms (Jira, Linear, etc.)

The pattern still applies — CLAUDE.md enforcement works regardless of platform. The sync script needs platform-specific API calls, but the concept is identical: read issue data, calculate velocity, update a dashboard.

---

## Minimum Viable SmartRepo

You don't need everything on day one. Start with just three things:

1. **CLAUDE.md** with template enforcement + time tracking rules
2. **Issue template** with an estimate requirement
3. **PR/MR template** with `Closes #XX` requirement

That alone gives you: estimates on every issue, auto-close on merge, and Claude prompting for time logging. Add milestone sync automation when you're ready for projected completion dates.

### Growing the System

| Stage | What You Add | What You Get |
|-------|-------------|-------------|
| **1. Rules** | CLAUDE.md + templates | Consistent issues and PRs |
| **2. Tracking** | Time estimate + spend enforcement | Actuals vs estimates |
| **3. Dashboards** | Milestone landing pages | Visual progress tracking |
| **4. Automation** | Sync script on a schedule | Projected completion dates |
| **5. Reporting** | "project status" query in CLAUDE.md | On-demand progress summaries |

---

## Scaling to Teams

For multi-person teams, add these rules to CLAUDE.md:

```markdown
## Assignment Rules
- Issues created unassigned (available pool)
- Claim with "start #N" (assigns to you)
- Max 2-3 active issues per person
- Don't assign others' work without asking

## Focus Table
- Milestone dashboard shows 2-4 currently active issues with assignees
- Update when starting or finishing work
- Provides at-a-glance view of who's working on what
```

---

## File Checklist

| File | Purpose | Required? |
|------|---------|-----------|
| `CLAUDE.md` | Rules, conventions, workflow triggers | Yes |
| Issue template | Auto-filled on new issue | Yes |
| PR/MR template | Auto-filled on new PR/MR | Yes |
| `docs/templates/milestone-dashboard.md` | Reference for milestone descriptions | Recommended |
| `docs/ProjectWorkflow.md` | Full workflow guide for contributors | Recommended |
| `tools/milestone-sync/sync.py` | Scheduled automation script | Optional |
| `tools/milestone-sync/config.yaml` | Sync configuration | Optional |

---

## Summary

A SmartRepo replaces traditional project management tools with three things:

1. **CLAUDE.md** — Policy as code. Claude reads it every session and enforces it.
2. **Templates** — Consistent artifacts that capture the data points velocity needs.
3. **A sync script** — Reads the platform API, calculates projections, updates dashboards.

The result: a repository that tracks its own progress, projects its own completion date, and nudges contributors toward consistency — with zero manual status updates.
