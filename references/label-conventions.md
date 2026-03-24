# Label Conventions

## Priority Labels

| Pattern | Example | Priority Value |
|---|---|---|
| `priority:critical` | `priority:critical` | 0 (highest) |
| `P0` | `P0` | 0 |
| `critical` | `critical` | 0 |
| `priority:high` | `priority:high` | 1 |
| `P1` | `P1` | 1 |
| `urgent` | `urgent` | 1 |
| `priority:medium` | `priority:medium` | 2 |
| `P2` | `P2` | 2 |
| `major` | `major` | 2 |
| `priority:low` | `priority:low` | 3 (lowest) |
| `P3` | `P3` | 3 |
| `minor` | `minor` | 3 |

Priority matching is case-insensitive. Separators `:`, `-`, `_` are interchangeable.

## Milestone Labels

| Pattern | Example | Extracted Value |
|---|---|---|
| `milestone:{name}` | `milestone:v2.0` | `v2.0` |
| `roadmap:{name}` | `roadmap:Q2-2026` | `Q2-2026` |
| `phase:{name}` | `phase:beta` | `beta` |

## Roadmap Tags

| Pattern | Example | Extracted Tag |
|---|---|---|
| `roadmap:{tag}` | `roadmap:Q2` | `Q2` |
| `epic:{tag}` | `epic:auth` | `auth` |
| `theme:{tag}` | `theme:performance` | `performance` |
| `track:{tag}` | `track:infra` | `infra` |

## Dependency Keywords

| Keyword | Direction | Example |
|---|---|---|
| `blocked by` | Current depends on referenced | `blocked by #123` |
| `depends on` | Current depends on referenced | `depends on #456` |
| `after` | Current depends on referenced | `after #10` |
| `requires` | Current depends on referenced | `requires #20` |
| `waiting on` | Current depends on referenced | `waiting on #30` |
| `blocks` | Referenced depends on current | `blocks #789` |
| `required by` | Referenced depends on current | `required by #50` |

Cross-repo references use `owner/repo#number` format (e.g., `blocked by other/repo#45`).
