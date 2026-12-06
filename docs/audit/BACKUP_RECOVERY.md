# Backup & Recovery Procedure

## Supabase PostgreSQL
1. **Automated Backups:** Enable daily Point-in-Time / scheduled backups in Supabase Project Settings.
2. **Manual Logical Backup:**
   ```bash
   pg_dump "$DATABASE_URL" --format=custom --no-owner --no-acl -f marginly_backup_$(date +%Y%m%d).dump
   ```
3. **Restoration Test (Staging Only — Never Against Production Without Approval):**
   ```bash
   pg_restore --clean --if-exists --no-owner --no-acl -d "$STAGING_DATABASE_URL" marginly_backup_YYYYMMDD.dump
   alembic upgrade head
   ```
4. **Firebase Storage:** Enable object versioning on the GCS/Firebase bucket (`gsutil versioning set on gs://scholardesk-ab418.firebasestorage.app`) to protect against accidental deletions.

*Note: Backup restoration was not executed in this local sandbox because no live Supabase PostgreSQL instance is connected locally.*
