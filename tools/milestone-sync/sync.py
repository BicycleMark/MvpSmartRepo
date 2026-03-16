#!/usr/bin/env python3
"""
SmartRepo Milestone Sync — GitHub Edition

Updates velocity, projected completion, progress hours, focus table, and
issue tables in GitHub milestone descriptions. Only modifies content between
AUTO markers, preserving all other content.

Estimates are read from labels (e.g., "estimate:4h").
Time spent is read from issue comments (e.g., "/spend 3h").

Usage:
    python sync.py --dry-run    # Preview without changes
    python sync.py              # Actually update milestones
    python sync.py --help       # Show help

Environment variables:
    GITHUB_TOKEN - GitHub personal access token (required unless gh CLI is configured)
    GITHUB_REPO  - Owner/repo (default: derived from git remote)
"""

import argparse
import os
import re
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

try:
    import requests
    import yaml
except ImportError:
    # Allow --help to work without dependencies installed
    if "--help" in sys.argv or "-h" in sys.argv:
        pass
    else:
        print("Missing dependencies. Install with: pip install -r requirements.txt")
        sys.exit(1)


def load_config() -> dict:
    """Load configuration from config.yaml."""
    config_path = Path(__file__).parent / "config.yaml"
    if not config_path.exists():
        print(f"Error: Config file not found at {config_path}")
        sys.exit(1)
    with open(config_path) as f:
        return yaml.safe_load(f)


def get_github_token() -> str:
    """Get GitHub token from environment or gh CLI."""
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        return token

    # Try gh CLI
    try:
        result = subprocess.run(
            ["gh", "auth", "token"],
            capture_output=True, text=True, check=True,
        )
        return result.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

    raise ValueError(
        "No GitHub token found.\n"
        "Either set GITHUB_TOKEN env var or authenticate with: gh auth login"
    )


def get_repo() -> str:
    """Get GitHub owner/repo from environment or git remote."""
    repo = os.environ.get("GITHUB_REPO") or os.environ.get("GITHUB_REPOSITORY")
    if repo:
        return repo

    try:
        result = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            capture_output=True, text=True, check=True,
        )
        url = result.stdout.strip()
        if "github.com" in url:
            if url.startswith("git@"):
                path = url.split(":")[-1]
            else:
                path = "/".join(url.split("/")[-2:])
            return path.replace(".git", "")
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

    raise ValueError(
        "No GitHub repo found.\n"
        "Either set GITHUB_REPO env var or add a github.com remote."
    )


class GitHubClient:
    """Simple GitHub API client."""

    def __init__(self, token: str, repo: str):
        self.token = token
        self.repo = repo
        self.base_url = "https://api.github.com"
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3+json",
        })

    def _repo_url(self) -> str:
        return f"{self.base_url}/repos/{self.repo}"

    def get_milestone(self, number: int) -> dict | None:
        """Get a milestone by number."""
        resp = self.session.get(f"{self._repo_url()}/milestones/{number}")
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json()

    def get_issues_by_milestone(self, number: int) -> list[dict]:
        """Get all issues (not PRs) for a milestone."""
        issues = []
        page = 1
        while True:
            resp = self.session.get(
                f"{self._repo_url()}/issues",
                params={
                    "milestone": number, "state": "all",
                    "per_page": 100, "page": page,
                },
            )
            resp.raise_for_status()
            page_issues = resp.json()
            if not page_issues:
                break
            # Filter out PRs (they also appear in /issues)
            issues.extend(i for i in page_issues if "pull_request" not in i)
            if len(page_issues) < 100:
                break
            page += 1
        return issues

    def get_issue_comments(self, issue_number: int) -> list[dict]:
        """Get all comments for an issue."""
        comments = []
        page = 1
        while True:
            resp = self.session.get(
                f"{self._repo_url()}/issues/{issue_number}/comments",
                params={"per_page": 100, "page": page},
            )
            resp.raise_for_status()
            page_comments = resp.json()
            if not page_comments:
                break
            comments.extend(page_comments)
            if len(page_comments) < 100:
                break
            page += 1
        return comments

    def get_merged_prs(self, milestone_number: int) -> list[dict]:
        """Get merged PRs for a milestone."""
        prs = []
        page = 1
        while True:
            resp = self.session.get(
                f"{self._repo_url()}/issues",
                params={
                    "milestone": milestone_number, "state": "closed",
                    "per_page": 100, "page": page,
                },
            )
            resp.raise_for_status()
            page_items = resp.json()
            if not page_items:
                break
            for item in page_items:
                if "pull_request" in item and item["pull_request"].get("merged_at"):
                    prs.append(item)
            if len(page_items) < 100:
                break
            page += 1
        return prs

    def update_milestone(self, number: int, description: str) -> bool:
        """Update a milestone's description."""
        resp = self.session.patch(
            f"{self._repo_url()}/milestones/{number}",
            json={"description": description},
        )
        return resp.status_code == 200

    def update_milestone_due(self, number: int, due_on: str) -> bool:
        """Update a milestone's due date (ISO 8601: YYYY-MM-DDT00:00:00Z)."""
        resp = self.session.patch(
            f"{self._repo_url()}/milestones/{number}",
            json={"due_on": f"{due_on}T00:00:00Z"},
        )
        return resp.status_code == 200


# ---------------------------------------------------------------------------
# Estimate & spend parsing (label + comment based)
# ---------------------------------------------------------------------------

def get_estimate_from_labels(issue: dict, prefix: str = "estimate:") -> float:
    """Parse estimate hours from labels like 'estimate:4h'."""
    for label in issue.get("labels", []):
        name = label.get("name", "") if isinstance(label, dict) else label
        if name.startswith(prefix):
            match = re.search(r"(\d+)", name[len(prefix):])
            if match:
                return float(match.group(1))
    return 0.0


def parse_spend_from_comments(comments: list[dict], prefix: str = "/spend ") -> float:
    """Sum /spend Xh from issue comments."""
    total = 0.0
    for comment in comments:
        body = comment.get("body", "")
        for match in re.finditer(rf"{re.escape(prefix)}(\d+\.?\d*)\s*h", body, re.IGNORECASE):
            total += float(match.group(1))
    return total


# ---------------------------------------------------------------------------
# Calculation helpers
# ---------------------------------------------------------------------------

def calculate_velocity(closed_issues: list[dict]) -> float:
    """Issues closed per active day."""
    if not closed_issues:
        return 0.0
    active_days = len({i["closed_at"][:10] for i in closed_issues if i.get("closed_at")})
    return len(closed_issues) / active_days if active_days else 0.0


def calculate_hours(
    issues: list[dict], spent_cache: dict[int, float], label_prefix: str = "estimate:"
) -> tuple[float, float, float]:
    """Return (done_hours, remaining_hours, actual_hours)."""
    done = sum(get_estimate_from_labels(i, label_prefix) for i in issues if i["state"] == "closed")
    remaining = sum(get_estimate_from_labels(i, label_prefix) for i in issues if i["state"] != "closed")
    actual = sum(spent_cache.get(i["number"], 0.0) for i in issues)
    return done, remaining, actual


def project_completion(remaining_hours: float, hours_per_day: float = 8.0, ratio: float = 0.35) -> date | None:
    """Projected completion date from remaining hours."""
    if remaining_hours <= 0:
        return date.today()
    days = remaining_hours / hours_per_day / ratio
    return date.today() + timedelta(days=int(days))


def find_focus_issues(issues: list[dict], max_items: int = 4) -> list[dict]:
    """Assigned but not closed issues, most recently updated first."""
    focus = [i for i in issues if i["state"] != "closed" and i.get("assignee")]
    focus.sort(key=lambda i: i.get("updated_at", ""), reverse=True)
    return focus[:max_items]


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------

def replace_auto_section(content: str, name: str, new_content: str) -> str:
    """Replace content between AUTO markers."""
    pattern = rf"(<!-- AUTO:{name}:start -->).*?(<!-- AUTO:{name}:end -->)"
    return re.sub(pattern, rf"\1\n{new_content}\n\2", content, flags=re.DOTALL)


def fmt_velocity(velocity: float, projected: date | None, scope_names: str) -> str:
    now = datetime.now().astimezone()
    synced = now.strftime("%b %-d, %I:%M %p %Z")
    proj = projected.strftime("%b %-d, %Y") if projected else "TBD"
    return f"**Velocity:** {velocity:.1f} issues/day | **Projected ({scope_names}):** {proj} | **Synced:** {synced}"


def fmt_progress(done: float, remaining: float, actual: float = 0) -> str:
    total = done + remaining
    return (
        "| Progress | Estimated | Actuals |\n"
        "|----------|-----------|---------|"
        f"\n| Done | {int(done)}h | {int(actual)}h |"
        f"\n| Remaining | {int(remaining)}h | - |"
        f"\n| **Total** | **{int(total)}h** | **{int(actual)}h** |"
    )


def fmt_focus(issues: list[dict]) -> str:
    if not issues:
        return "| Focus | Assignee |\n|-------|----------|\n| _No active issues_ | - |"
    lines = ["| Focus | Assignee |", "|-------|----------|"]
    for i in issues:
        title = i["title"][:30]
        user = i.get("assignee", {}).get("login", "-")
        lines.append(f"| #{i['number']} {title} | @{user} |")
    return "\n".join(lines)


def fmt_spent(hours: float) -> str:
    if hours == 0:
        return "-"
    if hours < 1:
        return f"{int(hours * 60)}m"
    whole = int(hours)
    mins = int((hours - whole) * 60)
    return f"{whole}h{mins}m" if mins else f"{whole}h"


def fmt_issues(issues: list[dict], spent_cache: dict[int, float], label_prefix: str = "estimate:") -> str:
    """Format issue tables grouped by section:* labels."""
    sections: dict[str, list[dict]] = {}
    for issue in issues:
        label_names = [
            (l.get("name", "") if isinstance(l, dict) else l)
            for l in issue.get("labels", [])
        ]
        section = next((l.replace("section:", "") for l in label_names if l.startswith("section:")), "unlabeled")
        sections.setdefault(section, []).append(issue)

    lines = ["## Issues (work in order)", ""]
    for slug in sorted(sections):
        group = sections[slug]
        name = slug.replace("-", " ").title()
        hours = sum(get_estimate_from_labels(i, label_prefix) for i in group)
        all_done = all(i["state"] == "closed" for i in group)
        marker = " — ALL DONE" if all_done else ""
        lines.append(f"### {name} ({int(hours)}h){marker}")
        lines.append("| # | Issue | Assignee | Est. | Actuals | Status |")
        lines.append("|---|-------|----------|------|---------|--------|")
        for i in sorted(group, key=lambda x: x["number"]):
            assignee = f"@{i['assignee']['login']}" if i.get("assignee") else "-"
            est_h = get_estimate_from_labels(i, label_prefix)
            est = f"{int(est_h)}" if est_h else "-"
            spent = fmt_spent(spent_cache.get(i["number"], 0.0))
            status = "Done" if i["state"] == "closed" else ""
            lines.append(f"| #{i['number']} | {i['title'][:50]} | {assignee} | {est} | {spent} | {status} |")
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Sync GitHub milestone dashboards with calculated statistics",
    )
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without updating GitHub")
    args = parser.parse_args()

    config = load_config()
    scope = config.get("calculation_scope", [])
    targets = config.get("sync_targets", [])
    proj_cfg = config.get("projection", {})
    focus_cfg = config.get("focus", {})
    est_cfg = config.get("estimates", {})
    dates_cfg = config.get("dates", {})
    label_prefix = est_cfg.get("label_prefix", "estimate:")
    spend_prefix = est_cfg.get("spend_prefix", "/spend ")

    if not scope:
        print("Error: No milestones in calculation_scope. Edit config.yaml.")
        sys.exit(1)

    try:
        token = get_github_token()
        repo = get_repo()
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)

    gh = GitHubClient(token, repo)

    # Collect all issues across calculation scope
    print(f"Collecting issues from {len(scope)} milestones...")
    all_issues: list[dict] = []
    scope_names: list[str] = []
    spent_cache: dict[int, float] = {}  # issue_number -> hours spent

    for ms in scope:
        number = ms["number"]
        milestone = gh.get_milestone(number)
        if milestone:
            scope_names.append(f"M{number}")
        issues = gh.get_issues_by_milestone(number)
        print(f"  Milestone {number}: {len(issues)} issues")

        # Fetch spend from comments for closed issues
        for issue in issues:
            if issue["state"] == "closed" and issue.get("comments", 0) > 0:
                comments = gh.get_issue_comments(issue["number"])
                spent = parse_spend_from_comments(comments, spend_prefix)
                if spent > 0:
                    spent_cache[issue["number"]] = spent

        all_issues.extend(issues)

    # Global stats
    closed = [i for i in all_issues if i["state"] == "closed"]
    velocity = calculate_velocity(closed)
    done_h, remain_h, actual_h = calculate_hours(all_issues, spent_cache, label_prefix)
    projected = project_completion(
        remain_h,
        proj_cfg.get("hours_per_active_day", 8.0),
        proj_cfg.get("active_day_ratio", 0.35),
    )

    names_str = " + ".join(scope_names)
    print(f"\nGlobal stats ({names_str}):")
    print(f"  Velocity: {velocity:.1f} issues/day")
    print(f"  Done: {int(done_h)}h | Remaining: {int(remain_h)}h | Actuals: {int(actual_h)}h")
    print(f"  Projected: {projected}\n")

    # Sync each target
    for target in targets:
        number = target["number"]
        print(f"Syncing Milestone {number}...")

        milestone = gh.get_milestone(number)
        if not milestone:
            print(f"  Warning: Milestone {number} not found, skipping")
            continue

        desc = milestone.get("description", "") or ""
        target_issues = gh.get_issues_by_milestone(number)

        # Fetch spend for target issues not already cached
        for issue in target_issues:
            if issue["number"] not in spent_cache and issue.get("comments", 0) > 0:
                comments = gh.get_issue_comments(issue["number"])
                spent = parse_spend_from_comments(comments, spend_prefix)
                if spent > 0:
                    spent_cache[issue["number"]] = spent

        focus = find_focus_issues(target_issues, focus_cfg.get("max_items", 4))
        ms_done, ms_remain, ms_actual = calculate_hours(target_issues, spent_cache, label_prefix)

        new_desc = desc
        new_desc = replace_auto_section(new_desc, "velocity", fmt_velocity(velocity, projected, names_str))
        new_desc = replace_auto_section(new_desc, "progress", fmt_progress(ms_done, ms_remain, ms_actual))
        new_desc = replace_auto_section(new_desc, "focus", fmt_focus(focus))
        new_desc = replace_auto_section(new_desc, "issues", fmt_issues(target_issues, spent_cache, label_prefix))

        desc_changed = new_desc != desc

        # Due date
        cur_due = milestone.get("due_on", "")[:10] if milestone.get("due_on") else None
        if dates_cfg.get("enabled", True) and dates_cfg.get("overwrite_due", True):
            if all(i["state"] == "closed" for i in target_issues) and target_issues:
                closed_dates = [i["closed_at"][:10] for i in target_issues if i.get("closed_at")]
                new_due = max(closed_dates) if closed_dates else None
            elif projected:
                new_due = projected.isoformat()
            else:
                new_due = None
        else:
            new_due = None

        due_changed = new_due and new_due != cur_due

        if not desc_changed and not due_changed:
            print("  No changes needed")
            continue

        if args.dry_run:
            if desc_changed:
                print("  Would update description (dry-run)")
            if due_changed:
                print(f"  Would update due date: {new_due} (was {cur_due})")
        else:
            ok = True
            if desc_changed:
                ok = gh.update_milestone(number, new_desc)
            if due_changed:
                ok = ok and gh.update_milestone_due(number, new_due)
            print(f"  Updated {'successfully' if ok else 'with errors'}")

    print("\nDone!")


if __name__ == "__main__":
    main()
