# Usage metrics: reporting real numbers

The old student-count claim was removed because it could not be proven.
This is how to get numbers you can stand behind instead.

Every chat request writes one row to `chat_metrics`: pseudonymous user
id (HMAC-SHA-256 with a server secret, `METRICS_HASH_SECRET` or
`JWT_SECRET`; sequential student ids cannot be dictionary-reversed
without the secret, but one student's rows are linkable to each other,
so this is pseudonymisation, not anonymisation), request type,
retrieval mode, abstained flag, citation count, latency, token counts and estimated cost.
No message text and no raw identifiers are stored.

## Run the report

Against a real deployment (with the school's permission to report
aggregates):

```bash
python scripts/usage_report.py --from 2027-01-01 --to 2027-01-31
python scripts/usage_report.py --format csv
```

Or as an admin: `GET /api/v1/admin/analytics/usage`.
Prometheus scraping: `GET /metrics` with header
`x-admin-token: $ADMIN_METRICS_TOKEN`.`; if no token is configured an
admin JWT is required instead. `/metrics` is never public.

Report only what the output shows, with the date range. Example honest
phrasing: "Between <from> and <to>, N distinct students asked M questions;
X% of answers cited a lesson source; abstention rate Y%."
