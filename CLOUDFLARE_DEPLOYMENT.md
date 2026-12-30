# Cloudflare deployment

## Architecture

- **Frontend:** Cloudflare Pages, built from `frontend/`.
- **API:** FastAPI in the `backend/Dockerfile`, exposed by a Cloudflare Worker and
  a Durable Object-managed Container.
- **Database:** The existing external PostgreSQL provider. Cloudflare does not
  replace or migrate the database.
- **Evidence and reports:** AES-256-GCM encrypted by the API, then stored in a
  private Cloudflare R2 bucket. Container disks are temporary.

Containers require a Workers Paid plan, a running Docker engine for deployment,
and the Durable Object scheduling policy used in `backend/wrangler.jsonc`.

## 1. Create the R2 bucket and API token

Create a private R2 bucket. Create S3 credentials scoped to that bucket with
object read, write, and delete permissions; the API uses delete for its storage
health check. Do not enable public bucket access. Keep the account ID, bucket
name, access key ID, and secret access key out of source control.

## 2. Configure and migrate existing files

Before deploying, migrate existing local evidence and reports while the current
API is stopped or uploads/report generation are paused:

1. In `backend/.env`, keep the database URLs and the existing AES key used by
   the current database records.
2. Set `STORAGE_BACKEND=r2` and configure `R2_ACCOUNT_ID`, `R2_BUCKET_NAME`,
   `R2_ACCESS_KEY_ID`, and `R2_SECRET_ACCESS_KEY`.
3. From the `backend/` directory, run `python -m scripts.migrate_storage_to_r2`.
4. Confirm it reports the number of records updated. The migration is
   repeatable, and it retains the original local files as a backup.

Do not change `AES_ENCRYPTION_KEY` during this migration: existing evidence
must be decrypted with the same key that encrypted it.

## 3. Deploy the API Container

From `backend/`, install Wrangler and sign in:

```powershell
npm ci
npx wrangler login
```

Create Worker secrets. Wrangler prompts for each value:

```powershell
npx wrangler secret put DATABASE_URL_DIRECT
npx wrangler secret put DATABASE_URL_POOLER
npx wrangler secret put JWT_SECRET
npx wrangler secret put AUDIT_HMAC_KEY
npx wrangler secret put ED25519_PRIVATE_KEY
npx wrangler secret put ED25519_PUBLIC_KEY
npx wrangler secret put AES_ENCRYPTION_KEY
npx wrangler secret put CORS_ORIGINS
npx wrangler secret put R2_ACCOUNT_ID
npx wrangler secret put R2_BUCKET_NAME
npx wrangler secret put R2_ACCESS_KEY_ID
npx wrangler secret put R2_SECRET_ACCESS_KEY
```

`CORS_ORIGINS` must be the exact HTTPS origin of the Pages site, without a
trailing slash (for example, `https://your-project.pages.dev`). Set the optional
SMS key only if SMS OTP is enabled:

```powershell
npx wrangler secret put TWO_FACTOR_API_KEY
```

Deploy the Worker and Container:

```powershell
npm run deploy
```

The API URL is the deployed Worker URL with `/api/v1` appended. Check
`<worker-url>/api/v1/system/health` after Cloudflare has finished provisioning
the first Container. The backend runs Alembic migrations at Container startup.
The first startup can take longer than later requests.

## 4. Deploy the frontend to Pages

Create a Pages project connected to the repository and set:

- Root directory: `frontend`
- Build command: `npm run build`
- Build output directory: `dist`
- Node.js version: `20` or later
- `VITE_API_BASE_URL`: `<worker-url>/api/v1`
- `VITE_USE_STUB_API`: `false`

Add the final Pages origin to the Worker secret `CORS_ORIGINS` and redeploy the
API if it changes. For a custom Pages domain, use that domain's HTTPS origin.

## File size and operational notes

- Cloudflare Free and Pro zones limit incoming request bodies to 100 MB. This
  project currently allows evidence files up to 500 MB, so uploads larger than
  the Cloudflare plan's request-body limit will be rejected before reaching the
  API. Review the account's current upload limit before accepting large files.
- R2 health checks write and delete a small temporary object. Keep those
  permissions available to the API token.
- The Container needs outbound internet access for the external PostgreSQL
  provider and R2's S3 endpoint.
- Durable Object-managed Containers keep their current image and environment
  while running. After changing backend code or rotating Worker secrets, allow
  the idle Container to stop (the configured timeout is 10 minutes); the next
  request starts it with the current image and settings.
- Keep the same `AES_ENCRYPTION_KEY` across deployments and backups. Losing or
  changing it makes previously stored evidence unreadable.
- The Worker uses one named Durable Object for this API deployment. Monitor
  Container capacity and Cloudflare limits as usage grows.
