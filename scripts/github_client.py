"""GitHub data fetcher using the gh CLI.

Wraps gh commands to fetch issues and comments for a given repository.
"""

import json
import subprocess
import sys

GH_TIMEOUT = 45

ISSUE_FIELDS = (
    "number,title,body,labels,assignees,milestone,state,"
    "createdAt,updatedAt,url"
)

# Keywords that indicate an issue body might contain dependency references
DEP_KEYWORDS = [
    "blocked by", "depends on", "blocks", "after #",
    "requires #", "waiting on", "unblocks", "required by",
]


def _run_gh(args, timeout=GH_TIMEOUT):
    """Execute a gh CLI command and return parsed JSON output.

    Args:
        args: List of command arguments (without 'gh' prefix).
        timeout: Timeout in seconds.

    Returns:
        Parsed JSON output from gh.

    Raises:
        RuntimeError: If gh fails or times out.
    """
    cmd = ["gh"] + args
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except FileNotFoundError:
        raise RuntimeError(
            "gh CLI not found. Install it: https://cli.github.com/"
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"gh CLI timed out after {timeout}s")

    if result.returncode != 0:
        stderr = result.stderr.strip()
        raise RuntimeError(f"gh command failed: {stderr}")

    if not result.stdout.strip():
        return []

    return json.loads(result.stdout)


def _normalize_issue(raw, repo):
    """Normalize a raw gh issue dict into our internal format."""
    labels = [lbl.get("name", "") for lbl in (raw.get("labels") or [])]
    assignees = [a.get("login", "") for a in (raw.get("assignees") or [])]
    milestone_obj = raw.get("milestone")
    milestone = milestone_obj.get("title") if milestone_obj else None

    return {
        "number": raw["number"],
        "title": raw.get("title", ""),
        "body": raw.get("body") or "",
        "labels": labels,
        "assignees": assignees,
        "milestone": milestone,
        "state": raw.get("state", "OPEN").lower(),
        "created_at": raw.get("createdAt", ""),
        "updated_at": raw.get("updatedAt", ""),
        "url": raw.get("url", ""),
        "comments": [],
        "_repo": repo,
    }


def _has_dep_keywords(text):
    """Check if text contains any dependency-related keywords."""
    lower = text.lower()
    return any(kw in lower for kw in DEP_KEYWORDS)


def _fetch_comments(repo, issue_number):
    """Fetch comments for a single issue."""
    try:
        data = _run_gh([
            "issue", "view", str(issue_number),
            "--repo", repo,
            "--json", "comments",
        ])
        raw_comments = data.get("comments", []) if isinstance(data, dict) else []
        return [{"body": c.get("body", "")} for c in raw_comments]
    except RuntimeError:
        print(
            f"Warning: could not fetch comments for {repo}#{issue_number}",
            file=sys.stderr,
        )
        return []


def fetch_issues(repo, state="open", milestone=None, assignee=None,
                 since=None, label_prefix=None):
    """Fetch issues from a GitHub repository.

    Args:
        repo: Repository in owner/repo format.
        state: Issue state filter (open, closed, all).
        milestone: Filter by milestone title.
        assignee: Filter by assignee login.
        since: ISO date string — only issues updated after this date.
        label_prefix: Only include issues with labels matching this prefix.

    Returns:
        List of normalized issue dicts.
    """
    args = [
        "issue", "list",
        "--repo", repo,
        "--json", ISSUE_FIELDS,
        "--limit", "1000",
        "--state", state,
    ]

    if milestone:
        args.extend(["--milestone", milestone])
    if assignee:
        args.extend(["--assignee", assignee])
    if label_prefix:
        args.extend(["--label", label_prefix])

    raw_issues = _run_gh(args)
    if not isinstance(raw_issues, list):
        raw_issues = []

    issues = [_normalize_issue(raw, repo) for raw in raw_issues]

    # Filter by since date if provided
    if since:
        issues = [i for i in issues if i["updated_at"] >= since]

    # Fetch comments only for issues with dependency keywords in body
    for issue in issues:
        if _has_dep_keywords(issue["body"]):
            issue["comments"] = _fetch_comments(repo, issue["number"])

    return issues
