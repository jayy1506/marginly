# Rollback Plan

1. **Frontend (Cloudflare Workers):**
   - Revert via Cloudflare Workers dashboard (**Deployments → Rollback to previous version**) or `git revert <commit>` followed by `npm run build && npx wrangler deploy`.
2. **Backend (Render):**
   - Trigger **Manual Deploy → Rollback to previous healthy commit** in Render dashboard.
   - If a schema migration was applied, inspect `alembic current` and run `alembic downgrade -1` only after verifying data compatibility and taking a Supabase snapshot.
3. **Local Workspace:**
   - All changes are uncommitted on the local branch; `git checkout -- <file>` reverts any individual file cleanly.
