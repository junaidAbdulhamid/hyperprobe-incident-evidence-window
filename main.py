"""Audit fictional observations without accessing any environment."""
import argparse
import json
from datetime import datetime
from pathlib import Path


def timestamp(s):
    if not isinstance(s, str) or "T" not in s:
        raise ValueError("timezone-aware ISO timestamps required")
    result = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if result.utcoffset() is None:
        raise ValueError("timezone-aware ISO timestamps required")
    return result


def label(s):
    if not isinstance(s, str) or not s.strip():
        raise ValueError("expected non-empty identifier")
    return s


def audit(doc):
    start, end = timestamp(doc["start"]), timestamp(doc["end"])
    replicas = doc["replicas"]
    if not isinstance(replicas, list) or not replicas:
        raise ValueError("replicas must be a non-empty list")
    expected = {label(r) for r in replicas}
    if len(expected) != len(replicas) or end <= start:
        raise ValueError("duplicate replica or invalid window")
    revision = label(doc["revision"])
    covered, ids, rows = set(), set(), []
    if not isinstance(doc["observations"], list):
        raise ValueError("observations must be a list")
    for row in doc["observations"]:
        ident, replica = label(row["id"]), label(row["replica"])
        if ident in ids:
            raise ValueError("duplicate observation identifier")
        ids.add(ident)
        at = timestamp(row["at"])
        reasons = []
        if not start <= at < end:
            reasons.append("outside_window")
        if label(row["revision"]) != revision:
            reasons.append("wrong_revision")
        if replica not in expected:
            reasons.append("unexpected_replica")
        if not reasons:
            covered.add(replica)
        rows.append(dict(id=ident, reasons=reasons))
    missing = sorted(expected - covered)
    return dict(decision="HOLD" if missing else "READY_FOR_REVIEW",
                covered=sorted(covered), missing=missing, observations=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    try:
        report = audit(json.loads(args.fixture.read_text(encoding="utf-8")))
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.exit(2, f"invalid fixture: {error}\n")
    print(json.dumps(report, indent=2))
    return int(report["decision"] == "HOLD")


if __name__ == "__main__":
    raise SystemExit(main())
