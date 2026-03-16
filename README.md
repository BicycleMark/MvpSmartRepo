# SmartRepo Starter Kit — GitHub Edition

A ready-to-fork template that turns any GitHub repository into a **SmartRepo** — where Claude Code acts as your AI project manager, enforcing conventions, tracking velocity, and projecting completion dates.

## What's Inside

```
MvpSmartRepo/
├── CLAUDE.md                                    # Rules engine (edit this!)
├── docs/
│   ├── SmartRepo.md                             # Full guide — how it all works
│   └── templates/
│       └── milestone-dashboard.md               # Milestone description template
├── tools/
│   └── milestone-sync/
│       ├── sync.py                              # Velocity calculator + dashboard updater
│       ├── config.yaml                          # Milestone numbers and settings
│       └── requirements.txt                     # Python dependencies
├── .github/
│   ├── ISSUE_TEMPLATE/task.yml                  # Issue form with estimate dropdown
│   └── pull_request_template.md                 # Auto-filled on new PRs
└── README.md                                    # This file
```

## Prerequisites

| Tool | Install |
|------|---------|
| **Claude Code** | `npm install -g @anthropic-ai/claude-code` |
| **gh** (GitHub CLI) | macOS: `brew install gh` / Linux: `apt install gh` / Windows: `winget install gh` |
| **Python 3.8+** | For milestone sync (optional) |
| **Git** | Your OS package manager |

Claude Code requires an [Anthropic API key](https://console.anthropic.com/) or a Claude Max subscription.

## Quick Start

### 1. Use this template or clone

**Option A: Use as template on GitHub (recommended)**

1. Go to https://github.com/BicycleMark/MvpSmartRepo
2. Click **Use this template** > **Create a new repository**
3. Name your repo, set visibility, click **Create repository**
4. Clone your new repo:

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git
cd YOUR_REPO
```

**Option B: Clone directly, then detach**

```bash
git clone https://github.com/BicycleMark/MvpSmartRepo.git
cd MvpSmartRepo
# See "Detach & Adopt" below to re-point to your own repo
```

### 2. Customize CLAUDE.md

Open `CLAUDE.md` and replace the `[YOUR PROJECT]` sections with your project details:

- Project name and description
- Tech stack
- Code conventions
- Common commands

The template enforcement, assignment rules, and time tracking sections are ready to use as-is.

### 3. Create estimate labels

GitHub doesn't have native time tracking, so SmartRepo uses labels:

```bash
# Create estimate labels (run once)
for h in 1 2 4 8 16; do
  gh label create "estimate:${h}h" --color "0E8A16" --description "Estimated ${h} hours"
done
```

### 4. Configure milestone sync (optional)

```bash
# Edit config.yaml with your milestone numbers
# Find numbers: gh api repos/OWNER/REPO/milestones | jq '.[].number'
vim tools/milestone-sync/config.yaml

# Install Python dependencies
pip install -r tools/milestone-sync/requirements.txt

# Test it
python tools/milestone-sync/sync.py --dry-run
```

### 5. Start Claude Code

```bash
claude
```

Claude reads `CLAUDE.md` automatically. Try:

- "create issue for Milestone 1: Set up CI pipeline"
- "project status"
- "check open issues"

## Detach & Adopt

To remove the starter origin and use your own repo:

```bash
# Remove the starter remote
git remote remove origin

# Add your own repo as origin
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git

# Push
git push -u origin main
```

## How It Works

```
CLAUDE.md (rules)
    |
    +-- Every issue gets estimate:Xh label
    +-- Every PR uses "Closes #XX"
    +-- Every close prompts for /spend comment
    |
    v
sync.py reads GitHub API
    |
    +-- Parses estimate labels + /spend comments
    +-- Calculates velocity (issues/day)
    +-- Projects completion date
    +-- Updates milestone dashboards
```

The full explanation is in [docs/SmartRepo.md](docs/SmartRepo.md).

## GitHub-Specific Features

| Feature | How It Works |
|---------|-------------|
| Time estimates | `estimate:4h` label on issues |
| Time spent | `/spend 3h` comment (parsed by sync script) |
| Auto-close | `Closes #XX` in PR description |
| Issue forms | YAML-based form with estimate dropdown |
| Milestones | Native — descriptions support markdown |
| API | Labels + comments parsed for time data |

## How Templates Work

**Issues** — GitHub auto-detects issue forms from `.github/ISSUE_TEMPLATE/`. The `task.yml` in this repo creates a structured form with an estimate dropdown when users click "New issue" in the web UI. No configuration needed.

**Pull Requests** — GitHub auto-fills new PRs with `.github/pull_request_template.md`. This is automatic once the file exists in the repo.

**Milestones** — GitHub has no auto-template for milestone descriptions. When you create a new milestone, copy the dashboard structure from [`docs/templates/milestone-dashboard.md`](docs/templates/milestone-dashboard.md) into the milestone description. The `<!-- AUTO:...:start/end -->` markers are what the sync script uses to update calculated sections.

## Scheduled Sync (GitHub Actions)

Add this to `.github/workflows/milestone-sync.yml`:

```yaml
name: Milestone Sync
on:
  schedule:
    - cron: '0 6 * * *'  # Daily at 6 AM UTC
  workflow_dispatch:       # Manual trigger

jobs:
  sync:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -r tools/milestone-sync/requirements.txt
      - run: python tools/milestone-sync/sync.py
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

The built-in `GITHUB_TOKEN` has sufficient permissions for reading issues and updating milestones.

## Learn More

- [Full SmartRepo Guide](docs/SmartRepo.md) — Detailed explanation of every component
- [Milestone Dashboard Template](docs/templates/milestone-dashboard.md) — How to structure milestone descriptions
- [Claude Code](https://claude.com/claude-code) — The AI assistant that powers SmartRepo
