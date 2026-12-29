# Security

- Report vulnerabilities privately to the repository owner. GitHub
  private vulnerability reporting is not enabled on this repository,
  so contact the owner through their GitHub profile
  (https://github.com/oma452) and ask for a private channel before
  sharing details; do not open a public issue with exploit details.
  Please include reproduction steps.
- Never commit secrets, API keys, tokens or real student data. Rotate any
  credential that was ever committed.
- Metrics store pseudonymous user ids only (HMAC with a server secret,
  `METRICS_HASH_SECRET` or `JWT_SECRET`); rows for one student are
  linkable to each other within a deployment, so this is
  pseudonymisation, not anonymisation. Message text is never stored
  in chat_metrics.
- Teacher and parent accounts are admin-provisioned: signup requires a
  pending record plus the one-time claim code issued with it (only its
  bcrypt hash is stored). Students may self-register; claiming a
  provisioned student record also requires its claim code. Pending
  records created before claim codes existed hold no valid code hash
  and must be re-provisioned by an admin.
- Email-verification links expire after 24 hours and password-reset
  links after 1 hour; both are bound to the password hash at issue
  time, so a reset link works once and a password change invalidates
  outstanding links. Links issued before this change no longer work.
- Auth endpoints are rate-limited per IP (`RATE_LIMIT_PER_MINUTE`,
  default 10). The limiter is in-process, so with N workers the
  effective limit is N times the configured value; use a shared
  limiter at the reverse proxy for multi-worker deployments.
- `/metrics` requires `ADMIN_METRICS_TOKEN` (constant-time compared)
  or, when no token is configured, an admin JWT. It is never public.
  Interactive docs can be disabled with `DOCS_ENABLED=false`.
- Uploaded lesson text is stored and rendered as plain text
  (`textContent`), never as HTML; uploads are capped by pages,
  extracted characters and chunk count.
- Demo accounts are seeded fake data with a public password; never reuse
  them or the demo seed on a real deployment.
