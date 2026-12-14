# Incident Evidence Window Receipt
Independent, offline Python prototype inspired by HyperProbe's evidence-first incident workflow. It does not connect to or reproduce HyperProbe. No production data or instrumentation: the input is a fictional export for a fictional order queue.

## Try it
Use Python 3.11+ (no dependencies).

```sh
python main.py demo.json
python -m unittest -v
```

The demo returns HOLD (exit 1): east is covered, west is not. A west observation predates the incident and another is from the old release. A north observation can't count toward the declared replica set. Matching timestamps use a half-open interval [start, end) and compare timezone-aware instants. An observation may have multiple exclusion reasons. Multiple valid observations on one replica count as coverage for only that replica. READY_FOR_REVIEW (exit 0) means each declared replica has at least one in-window observation for the specified revision. Malformed input exits 2.

Coverage does not establish causality, validate source integrity, or prove that a query and its observations represent all traffic. Replica IDs and revision labels are exact strings; all inputs are operator-supplied.
