import json
from datetime import datetime, timezone, timedelta
from collections import defaultdict

FIXTURES = [
    {
        "assignment_id": "RA-001",
        "project": "postfiat-core",
        "contributor": "alice",
        "role_slot": "lead_maintainer",
        "authorization_state": "authorized",
        "recent_rewarded_activity": 14,
        "outstanding_load": 3,
        "last_confirmed": "2026-04-20T10:00:00Z",
    },
    {
        "assignment_id": "RA-002",
        "project": "postfiat-core",
        "contributor": "bob",
        "role_slot": "reviewer",
        "authorization_state": "not_authorized",
        "recent_rewarded_activity": 2,
        "outstanding_load": 0,
        "last_confirmed": "2026-03-01T08:00:00Z",
    },
    {
        "assignment_id": "RA-003",
        "project": "postfiat-core",
        "contributor": "carol",
        "role_slot": "backup_maintainer",
        "authorization_state": "authorized",
        "recent_rewarded_activity": 0,
        "outstanding_load": 0,
        "last_confirmed": "2025-11-10T12:00:00Z",
    },
    {
        "assignment_id": "RA-004",
        "project": "settlement-engine",
        "contributor": "dave",
        "role_slot": "lead_maintainer",
        "authorization_state": "authorized",
        "recent_rewarded_activity": 22,
        "outstanding_load": 11,
        "last_confirmed": "2026-04-21T09:00:00Z",
    },
    {
        "assignment_id": "RA-005",
        "project": "settlement-engine",
        "contributor": "eve",
        "role_slot": "reviewer",
        "authorization_state": "authorized",
        "recent_rewarded_activity": 1,
        "outstanding_load": 0,
        "last_confirmed": "2025-12-05T14:00:00Z",
    },
    {
        "assignment_id": "RA-006",
        "project": "settlement-engine",
        "contributor": "frank",
        "role_slot": "backup_maintainer",
        "authorization_state": "not_authorized",
        "recent_rewarded_activity": 0,
        "outstanding_load": 2,
        "last_confirmed": "2026-01-15T16:00:00Z",
    },
    {
        "assignment_id": "RA-007",
        "project": "task-router",
        "contributor": "alice",
        "role_slot": "reviewer",
        "authorization_state": "authorized",
        "recent_rewarded_activity": 8,
        "outstanding_load": 5,
        "last_confirmed": "2026-04-18T11:00:00Z",
    },
    {
        "assignment_id": "RA-008",
        "project": "task-router",
        "contributor": "grace",
        "role_slot": "lead_maintainer",
        "authorization_state": "authorized",
        "recent_rewarded_activity": 5,
        "outstanding_load": 9,
        "last_confirmed": "2026-04-19T07:00:00Z",
    },
    {
        "assignment_id": "RA-009",
        "project": "governance-portal",
        "contributor": "heidi",
        "role_slot": "lead_maintainer",
        "authorization_state": "authorized",
        "recent_rewarded_activity": 3,
        "outstanding_load": 4,
        "last_confirmed": "2026-03-28T13:00:00Z",
    },
    {
        "assignment_id": "RA-010",
        "project": "governance-portal",
        "contributor": "bob",
        "role_slot": "backup_maintainer",
        "authorization_state": "authorized",
        "recent_rewarded_activity": 0,
        "outstanding_load": 0,
        "last_confirmed": "2025-10-02T09:00:00Z",
    },
    {
        "assignment_id": "RA-011",
        "project": "reward-pipeline",
        "contributor": "carol",
        "role_slot": "lead_maintainer",
        "authorization_state": "authorized",
        "recent_rewarded_activity": 18,
        "outstanding_load": 2,
        "last_confirmed": "2026-04-22T06:00:00Z",
    },
    {
        "assignment_id": "RA-012",
        "project": "reward-pipeline",
        "contributor": "dave",
        "role_slot": "reviewer",
        "authorization_state": "authorized",
        "recent_rewarded_activity": 7,
        "outstanding_load": 3,
        "last_confirmed": "2026-04-10T15:00:00Z",
    },
    {
        "assignment_id": "RA-013",
        "project": "reward-pipeline",
        "contributor": "eve",
        "role_slot": "backup_maintainer",
        "authorization_state": "not_authorized",
        "recent_rewarded_activity": 0,
        "outstanding_load": 0,
        "last_confirmed": "2025-09-20T18:00:00Z",
    },
    {
        "assignment_id": "RA-014",
        "project": "governance-portal",
        "contributor": "frank",
        "role_slot": "reviewer",
        "authorization_state": "authorized",
        "recent_rewarded_activity": 6,
        "outstanding_load": 7,
        "last_confirmed": "2026-04-17T10:00:00Z",
    },
]

NOW = datetime(2026, 4, 22, 12, 0, 0, tzinfo=timezone.utc)

STALE_THRESHOLD_DAYS = 120
OVERLOAD_THRESHOLD = 8
ACTIVITY_DEAD_THRESHOLD = 0
CONFIRMATION_THRESHOLD_DAYS = 60


def parse_ts(ts_str):
    return datetime.fromisoformat(ts_str.replace("Z", "+00:00"))


def classify(row):
    reasons = []
    label = "CLEAN"
    severity = 0
    remediation = "keep"

    is_unauthorized = row["authorization_state"] != "authorized"
    last_ts = parse_ts(row["last_confirmed"])
    days_since_confirm = (NOW - last_ts).days
    is_stale = days_since_confirm > STALE_THRESHOLD_DAYS and row["recent_rewarded_activity"] == ACTIVITY_DEAD_THRESHOLD
    is_overloaded = row["outstanding_load"] >= OVERLOAD_THRESHOLD
    is_missing_confirmation = (
        days_since_confirm > CONFIRMATION_THRESHOLD_DAYS
        and not is_unauthorized
        and not is_stale
        and row["recent_rewarded_activity"] > 0
    )

    if is_unauthorized:
        label = "UNAUTHORIZED_ROLE"
        severity = 90
        remediation = "remove"
        reasons.append(f"authorization_state={row['authorization_state']}")
        return label, severity, remediation, reasons

    if is_stale:
        label = "STALE_ROLE"
        severity = 70
        remediation = "freeze"
        reasons.append(f"no_activity_for={days_since_confirm}d")
        return label, severity, remediation, reasons

    if is_overloaded:
        label = "OVERLOAD_RISK"
        severity = 50
        remediation = "replace"
        reasons.append(f"outstanding_load={row['outstanding_load']}")
        return label, severity, remediation, reasons

    if is_missing_confirmation:
        label = "MISSING_CONFIRMATION"
        severity = 30
        remediation = "escalate"
        reasons.append(f"last_confirmed_{days_since_confirm}d_ago")
        return label, severity, remediation, reasons

    reasons.append("all_checks_passed")
    return label, severity, remediation, reasons


def reconcile():
    classified = []
    conflict_type_counts = defaultdict(int)
    project_conflicts = defaultdict(int)
    contributor_conflicts = defaultdict(int)
    projects_seen = set()
    contributors_seen = set()
    impacted_projects = set()
    impacted_contributors = set()

    for row in FIXTURES:
        label, severity, remediation, reasons = classify(row)
        entry = {
            "assignment_id": row["assignment_id"],
            "project": row["project"],
            "contributor": row["contributor"],
            "role_slot": row["role_slot"],
            "classification": label,
            "severity": severity,
            "remediation": remediation,
            "reasons": reasons,
            "authorization_state": row["authorization_state"],
            "recent_rewarded_activity": row["recent_rewarded_activity"],
            "outstanding_load": row["outstanding_load"],
            "last_confirmed": row["last_confirmed"],
        }
        classified.append(entry)

        projects_seen.add(row["project"])
        contributors_seen.add(row["contributor"])

        if label != "CLEAN":
            conflict_type_counts[label] += 1
            impacted_projects.add(row["project"])
            impacted_contributors.add(row["contributor"])
            project_conflicts[row["project"]] += 1
            contributor_conflicts[row["contributor"]] += 1

    total_conflicts = sum(conflict_type_counts.values())

    cleanup_queue = sorted(
        [e for e in classified if e["classification"] != "CLEAN"],
        key=lambda x: (-x["severity"], x["assignment_id"]),
    )

    project_rollup = {}
    for proj in sorted(projects_seen):
        proj_entries = [e for e in classified if e["project"] == proj]
        proj_conflicts = [e for e in proj_entries if e["classification"] != "CLEAN"]
        project_rollup[proj] = {
            "total_assignments": len(proj_entries),
            "conflict_count": len(proj_conflicts),
            "conflict_types": sorted(set(e["classification"] for e in proj_conflicts)) if proj_conflicts else [],
            "contributors_affected": sorted(set(e["contributor"] for e in proj_conflicts)) if proj_conflicts else [],
        }

    contributor_rollup = {}
    for contrib in sorted(contributors_seen):
        contrib_entries = [e for e in classified if e["contributor"] == contrib]
        contrib_conflicts = [e for e in contrib_entries if e["classification"] != "CLEAN"]
        contributor_rollup[contrib] = {
            "total_assignments": len(contrib_entries),
            "conflict_count": len(contrib_conflicts),
            "conflict_types": sorted(set(e["classification"] for e in contrib_conflicts)) if contrib_conflicts else [],
            "projects_affected": sorted(set(e["project"] for e in contrib_conflicts)) if contrib_conflicts else [],
        }

    report = {
        "reconciliation_timestamp": NOW.isoformat(),
        "total_assignments": len(FIXTURES),
        "total_projects": len(projects_seen),
        "total_contributors": len(contributors_seen),
        "conflict_count": total_conflicts,
        "conflict_type_counts": dict(sorted(conflict_type_counts.items())),
        "impacted_project_count": len(impacted_projects),
        "impacted_contributor_count": len(impacted_contributors),
        "project_rollup": project_rollup,
        "contributor_rollup": contributor_rollup,
        "prioritized_roster_cleanup_queue": cleanup_queue,
    }

    return report


if __name__ == "__main__":
    report = reconcile()
    print(json.dumps(report, indent=2))
