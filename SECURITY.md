# Security

- Report vulnerabilities privately to the repository owner via GitHub
  (Security tab / private vulnerability reporting) instead of a public
  issue. Please include reproduction steps.
- Never commit secrets, API keys, tokens or real student data. Rotate any
  credential that was ever committed.
- Metrics store hashed user ids only; message text is never stored in
  chat_metrics.
- Demo accounts are seeded fake data with a public password; never reuse
  them or the demo seed on a real deployment.
