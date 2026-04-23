# Role Authorization Reconciler

Deterministic Python reducer that reconciles project role assignments against an authorization source of truth and recent activity, classifies each conflicted role, and emits a prioritized cleanup queue.

## What it does

- Scans a set of role-assignment records across multiple projects and contributors
- Classifies each assignment as one of: `CLEAN`, `UNAUTHORIZED_ROLE`, `STALE_ROLE`, `OVERLOAD_RISK`, or `MISSING_CONFIRMATION`
- Assigns a severity score and recommended remediation action (keep / remove / freeze / replace / escalate)
- Produces project-level and contributor-level rollups with conflict counts
- Outputs a ranked cleanup queue sorted by governance risk

## Classification logic

| Classification | Severity | Condition | Remediation |
|---|---|---|---|
| `UNAUTHORIZED_ROLE` | 90 | `authorization_state != "authorized"` | remove |
| `STALE_ROLE` | 70 | No recent activity AND last confirmed > 120 days ago | freeze |
| `OVERLOAD_RISK` | 50 | Outstanding load >= 8 tasks | replace |
| `MISSING_CONFIRMATION` | 30 | Last confirmed > 60 days ago, still active, not stale/unauthorized | escalate |
| `CLEAN` | 0 | All checks passed | keep |

Higher severity items appear first in the cleanup queue. Ties are broken by assignment ID.

## Usage

```bash
python3 role_authorization_reconciler.py
```

Outputs deterministic JSON to stdout. No external dependencies — uses only the Python standard library.

## Output fields

- `total_assignments` — total number of role-assignment rows processed
- `conflict_count` — number of non-CLEAN assignments
- `conflict_type_counts` — breakdown by classification label
- `impacted_project_count` — number of projects with at least one conflict
- `impacted_contributor_count` — number of contributors with at least one conflict
- `project_rollup` — per-project conflict summary
- `contributor_rollup` — per-contributor conflict summary
- `prioritized_roster_cleanup_queue` — ordered list of non-CLEAN assignments with severity, remediation, and reasons

## Extending

Replace the `FIXTURES` list with your own data source. Each row needs:

- `assignment_id`, `project`, `contributor`, `role_slot`
- `authorization_state` (`"authorized"` or `"not_authorized"`)
- `recent_rewarded_activity` (integer count)
- `outstanding_load` (integer count)
- `last_confirmed` (ISO 8601 timestamp)

Adjust threshold constants (`STALE_THRESHOLD_DAYS`, `OVERLOAD_THRESHOLD`, `CONFIRMATION_THRESHOLD_DAYS`) as needed.

## License

MIT
