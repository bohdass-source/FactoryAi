# Analytics Metric Definitions

## Periods

All period-sensitive metrics use `timestamp >= now() - days`.

- failures use `failures.detected_at`;
- tickets use `maintenance_tickets.created_at`;
- MTTR uses `failures.detected_at` for the period boundary.

The API bounds `days` to `1..3650`; Phase 25 should use 30, 90, or 365.

## Metrics

- Failures by machine: count failures grouped by machine, descending count with machine-code tie-breaker.
- Failures by month: PostgreSQL `date_trunc('month', detected_at)`. Months with no failures are omitted; clients may fill zero buckets for charts.
- Failures by type: count grouped by the existing `failure_type` field, descending count then type.
- Tickets by status/priority: count tickets created during the selected period, grouped by existing enum values.
- MTTR: only resolved failures with `resolved_at >= detected_at`; average and PostgreSQL median duration in hours. Empty result returns zero values.
- Problematic machines: transparent raw metrics from period failures plus all current open tickets; sorted by critical count, high-severity count, total failures, then machine code. No opaque AI score is used.

All endpoints are authenticated, read-only, bounded, and backed by PostgreSQL queries.
