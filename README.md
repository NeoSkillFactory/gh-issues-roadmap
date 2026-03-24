# gh-issues-roadmap

![Audit](https://img.shields.io/badge/audit%3A%20PASS-brightgreen) ![License](https://img.shields.io/badge/license-MIT-blue) ![OpenClaw](https://img.shields.io/badge/OpenClaw-skill-orange)

> Converts GitHub Issues with labels into a dependency-aware JSON roadmap with priority levels and topological sorting. Use when: generate roadmap from github issues, export github issues as json roadmap, create roadmap from labels, github issue dependencies to json, build project roadmap from repo.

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

## Configuration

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

## Installation

### OpenClaw (recommended)

Copy the skill into your OpenClaw skills directory:

```bash
git clone https://github.com/NeoSkillFactory/gh-issues-roadmap.git
cp -r gh-issues-roadmap ~/.openclaw/skills/gh-issues-roadmap
```

## License

MIT © NeoSkillFactory
