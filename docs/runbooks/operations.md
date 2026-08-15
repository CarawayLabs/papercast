# Papercast operations runbook

## Backup and restore

Enable daily DigitalOcean Managed PostgreSQL backups and Spaces versioning/lifecycle retention. Before release, export a logical PostgreSQL backup with `pg_dump --format=custom`, record the database revision (`alembic current`), and inventory Spaces object counts. Restore into a separate database with `pg_restore`, point a nonproduction app at the restored database and bucket copy, run `/health/ready`, and verify a known episode. Never rehearse by overwriting production.

## Feed-token incident

Use the owner's Settings action to rotate the feed token. The prior RSS and enclosure URLs immediately return 404. Provide the new URL only through an authenticated channel. Rotation does not make an already-downloaded podcast file disappear from a subscriber's device.

## Deployment rollback

Inspect `doctl apps list-deployments $DO_APP_ID`. Roll back application code through the DigitalOcean deployment UI or redeploy the last known-good commit. Database migrations must remain backward compatible for one release; use a tested forward-fix for data migrations rather than destructive production downgrades.

## Security release checks

Run the quality gate, dependency audit, container image scan, two-user isolation suite, and secret scan. Confirm private Spaces ACLs, secure cookies, restricted database trusted sources, least-privilege Spaces credentials, GitHub production-environment approvals, and token rotation. Logs must not contain emails, source/script text, tokens, provider keys, or signed URLs.

## Diagnostics

Use `/admin/jobs` for bounded queue status and `scripts/status.ps1 -AppId <id>` for deployment state. Use request/job IDs to correlate events. Do not paste source content, credentials, raw tokens, or signed URLs into tickets.

