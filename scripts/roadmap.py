#!/usr/bin/env python3
"""Entry point for gh-issues-roadmap.

Fetches GitHub issues, classifies labels, builds dependency graph,
and outputs a structured JSON roadmap to stdout.
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from github_client import fetch_issues
from label_patterns import classify
from graph import build_graph, topological_sort


def parse_args(argv=None):
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Convert GitHub Issues into a JSON roadmap"
    )
    parser.add_argument("--repo", help="Single owner/repo")
    parser.add_argument("--repos", help="Comma-separated owner/repo list")
    parser.add_argument("--state", default="open",
                        choices=["open", "closed", "all"])
    parser.add_argument("--milestone", help="Filter by milestone title")
    parser.add_argument("--label-prefix", help="Filter by label prefix")
    parser.add_argument("--assignee", help="Filter by assignee login")
    parser.add_argument("--since", help="ISO date — issues updated after")
    parser.add_argument("--output", default="-",
                        help="Output file path or - for stdout")
    return parser.parse_args(argv)


def _get_repos(args):
    """Extract repo list from arguments."""
    if args.repos:
        return [r.strip() for r in args.repos.split(",") if r.strip()]
    if args.repo:
        return [args.repo]
    return []


def _classify_issues(issues):
    """Apply label classification to each issue."""
    for issue in issues:
        classification = classify(issue.get("labels", []))
        issue["priority"] = classification["priority"]
        issue["priority_label"] = classification["priority_label"]
        issue["milestone_label"] = classification["milestone_label"]
        issue["roadmap_tags"] = classification["roadmap_tags"]
    return issues


def _build_item(issue, sorted_ids, dep_edges, cycle_nodes):
    """Build a single roadmap item dict."""
    repo = issue["_repo"]
    issue_id = f"{repo}#{issue['number']}"

    blocked_by = [
        e["to"] for e in dep_edges
        if e["from"] == issue_id and not e.get("external", False)
    ]
    blocks = [
        e["from"] for e in dep_edges
        if e["to"] == issue_id and not e.get("external", False)
    ]

    return {
        "id": issue_id,
        "repo": repo,
        "number": issue["number"],
        "title": issue["title"],
        "state": issue["state"],
        "priority": issue["priority"],
        "priority_label": issue["priority_label"],
        "milestone": issue.get("milestone") or issue.get("milestone_label"),
        "roadmap_tags": issue.get("roadmap_tags", []),
        "assignees": issue.get("assignees", []),
        "blocked_by": blocked_by,
        "blocks": blocks,
        "in_cycle": issue_id in cycle_nodes,
        "url": issue.get("url", ""),
        "created_at": issue.get("created_at", ""),
        "updated_at": issue.get("updated_at", ""),
    }


def _compute_summary(items):
    """Compute summary statistics."""
    by_priority = {}
    by_milestone = {}
    blocked = 0
    closed = 0

    for item in items:
        plabel = item["priority_label"] or "unset"
        by_priority[plabel] = by_priority.get(plabel, 0) + 1

        ms = item["milestone"] or "none"
        by_milestone[ms] = by_milestone.get(ms, 0) + 1

        if item["blocked_by"]:
            blocked += 1
        if item["state"] == "closed":
            closed += 1

    total = len(items)
    return {
        "total_items": total,
        "by_priority": by_priority,
        "by_milestone": by_milestone,
        "blocked_count": blocked,
        "unblocked_count": total - blocked,
        "completion_pct": round(closed / total * 100, 1) if total else 0.0,
        "cycle_count": sum(1 for i in items if i["in_cycle"]),
    }


def run(argv=None):
    """Main entry point. Returns the roadmap dict."""
    args = parse_args(argv)
    repos = _get_repos(args)

    if not repos:
        print("Error: --repo or --repos is required", file=sys.stderr)
        sys.exit(1)

    # Validate --since format
    if args.since:
        try:
            datetime.fromisoformat(args.since.replace("Z", "+00:00"))
        except ValueError:
            print("Error: --since must be ISO format (YYYY-MM-DD)", file=sys.stderr)
            sys.exit(1)

    all_issues = []
    warnings = []

    for repo in repos:
        try:
            issues = fetch_issues(
                repo,
                state=args.state,
                milestone=args.milestone,
                assignee=args.assignee,
                since=args.since,
                label_prefix=args.label_prefix,
            )
            all_issues.extend(issues)
        except RuntimeError as e:
            warnings.append(f"{repo}: {e}")
            if len(repos) == 1:
                print(f"Error: {e}", file=sys.stderr)
                sys.exit(1)

    # Classify labels
    all_issues = _classify_issues(all_issues)

    # Build graph and sort
    edges, known_ids, priority_map = build_graph(all_issues)
    sorted_ids, dep_edges, cycles = topological_sort(edges, known_ids, priority_map)

    cycle_nodes = set()
    for cycle in cycles:
        cycle_nodes.update(cycle)

    # Build issue lookup
    issue_map = {}
    for issue in all_issues:
        iid = f"{issue['_repo']}#{issue['number']}"
        issue_map[iid] = issue

    # Order items by topological sort
    items = []
    for iid in sorted_ids:
        if iid in issue_map:
            items.append(_build_item(issue_map[iid], sorted_ids, dep_edges, cycle_nodes))

    roadmap = {
        "version": "1.0.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "repos": repos,
        "items": items,
        "dependencies": dep_edges,
        "cycles": cycles,
        "summary": _compute_summary(items),
    }

    if warnings:
        roadmap["warnings"] = warnings

    output = json.dumps(roadmap, indent=2)

    if args.output == "-":
        print(output)
    else:
        with open(args.output, "w") as f:
            f.write(output)

    return roadmap


if __name__ == "__main__":
    run()
