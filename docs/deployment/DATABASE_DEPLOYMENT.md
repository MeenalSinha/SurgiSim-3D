# Database Deployment & Backup

- **Migrations:** Executed once before `backend` starts via `migrate` service (`alembic upgrade head`), ensuring single-writer schema upgrades (`0001_initial_schema`, `0002_system_events`, `0003_nullable_qnx_telemetry`).
- **Backup (PostgreSQL):**
  `docker compose exec postgres pg_dump -U surgisim -Fc surgisim_rt > backup_$(date +%Y%m%d).dump`
- **Restore (PostgreSQL):**
  `docker compose exec -T postgres pg_restore -U surgisim -d surgisim_rt --clean --if-exists < backup.dump`
- **Verification:** Append-only triggers on `audit_events` and `system_events` are preserved across migrations and logical dumps (`pg_dump`/`pg_restore`).
