# Milestone Dashboard Template

Use this template when creating milestone descriptions on your issue tracker.

---

## Template

```markdown
<!-- AUTO:velocity:start -->
**Velocity:** [X.X] issues/day | **Projected Completion:** [Date] | **Synced:** [Timestamp]
<!-- AUTO:velocity:end -->

---

[One-sentence description of what this milestone delivers.]

**Exit Criteria:** [Specific, measurable criteria that define "done" for this milestone.]

<!-- AUTO:progress:start -->
| Progress | Hours |
|----------|-------|
| Done | [X]h |
| Remaining | [Y]h |
| **Total** | **[Z]h** |
<!-- AUTO:progress:end -->

<!-- AUTO:focus:start -->
| Focus | Assignee |
|-------|----------|
| #[N] [Brief title] | @[username] |
| #[N] [Brief title] | @[username] |
<!-- AUTO:focus:end -->

## Goals

- [ ] [Goal 1]
- [ ] [Goal 2]
- [ ] [Goal 3]

<!-- AUTO:issues:start -->
## Issues (work in order)

### [Section Name] ([X]h)
| # | Issue | Assignee | Hours | Status |
|---|-------|----------|-------|--------|
| #[N] | [Issue title] | @[username] | [X] | |
| #[N] | [Issue title] | @[username] | [X] | Done |

### [Section Name] ([X]h)
| # | Issue | Assignee | Hours | Status |
|---|-------|----------|-------|--------|
| #[N] | [Issue title] | @[username] | [X] | |
<!-- AUTO:issues:end -->

**Deferred to Milestone [X]:**
- [Feature 1]
- [Feature 2]
```

---

## AUTO Markers

The sync script (`tools/milestone-sync/sync.py`) only modifies content between `<!-- AUTO:...:start -->` and `<!-- AUTO:...:end -->` marker pairs. Everything outside these markers is yours to edit freely.

| Marker | What It Updates |
|--------|----------------|
| `velocity` | Issues/day rate, projected completion date, sync timestamp |
| `progress` | Done/Remaining/Total hours table |
| `focus` | Currently assigned (in-progress) issues |
| `issues` | Full issue tables grouped by section labels |

## Guidelines

### Section Organization
- Group related issues into logical sections using labels (e.g., `section:auth`, `section:ui`)
- Order sections by dependency (earlier sections first)
- Include hour subtotal in section header: `### Section Name (Xh)`

### Hour Estimates
- Base estimates on similar completed work
- Include time for testing and code review
- Round to nearest hour for simplicity

### Focus Table
- Shows 2-4 issues currently being worked on
- Updated automatically from assigned + open issues
- Provides at-a-glance view of current sprint work

### Goals Checklist
- Use `- [ ]` for unchecked items, `- [x]` for completed
- Goals should be user-visible outcomes, not implementation tasks
- Keep to 10-15 goals maximum
