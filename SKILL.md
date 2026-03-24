---
name: gh-issues-roadmap
description: "Converts GitHub Issues with labels into a dependency-aware JSON roadmap with priority levels and topological sorting. Use when: generate roadmap from github issues, export github issues as json roadmap, create roadmap from labels, github issue dependencies to json, build project roadmap from repo."
version: 1.0.0
metadata: {"openclaw": {"emoji": "🗺️", "requires": {"bins": ["python3", "gh"]}}}
---

# gh-issues-roadmap

Converts GitHub Issues with specific labels into a structured JSON roadmap with priority levels, dependency tracking, and topological sorting. The output includes milestone grouping, blocked/unblocked status, and summary statistics.

## Usage

```bash
# Single repo — outputs JSON to stdout
python3 scripts/roadmap.py --repo owner/repo

# Multiple repos with cross-repo dependency tracking
python3 scripts/roadmap.py --repos owner/repo1,owner/repo2

# With filters
python3 scripts/roadmap.py --repo owner/repo --milestone v2.0 --state open --assignee alice

# Save to file
python3 scripts/roadmap.py --repo owner/repo --output roadmap.json
```

## Options

| Flag | Type | Default | Description |
|---|---|---|---|
| `--repo` | string | (required) | Single `owner/repo` target |
| `--repos` | string | None | Comma-separated list of `owner/repo` |
| `--state` | string | `open` | Issue state: `open`, `closed`, `all` |
| `--milestone` | string | None | Filter by milestone title |
| `--label-prefix` | string | None | Only include issues matching this label prefix |
| `--assignee` | string | None | Filter by assignee login |
| `--since` | string | None | ISO date — only issues updated after this |
| `--output` | string | `-` | File path or `-` for stdout |

## When to use / When NOT to use

| Use when | Do NOT use when |
|---|---|
| You need a structured roadmap from GitHub Issues | Issues don't use labels or dependency keywords |
| You want dependency-ordered task lists | You need real-time project management (use a PM tool) |
| You need to merge roadmaps across multiple repos | You only have a handful of issues with no dependencies |
| You want to detect circular dependencies | You need Gantt charts or timeline views |

## Orchestration Instructions

1. Parse the user's request to extract repo name(s), filters, and output preferences.
2. Build the CLI command from extracted parameters.
3. Execute `python3 scripts/roadmap.py --repo owner/repo [filters]` and capture stdout.
4. Return the JSON to the user, optionally summarizing key stats from the `summary` field.
5. If the script exits non-zero, relay the stderr message to the user.

## Edge Cases and Limitations

- **Issue limit**: Fetches up to 1000 issues per repo via `gh issue list --limit 1000`. Repos with more issues may have incomplete results.
- **Circular dependencies**: Detected and reported in the `cycles` array. Cyclic issues are appended after topologically sorted items.
- **Cross-repo references**: Supported via `owner/repo#number` syntax. References to issues not in the fetched set are marked as `external`.
- **Comment scanning**: Only fetches comments for issues whose body contains dependency keywords, to minimize API calls.
- **Authentication**: Requires `gh auth login` to have been completed. Unauthenticated requests will fail.
