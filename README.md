# AppHub

One place for all your resources — DevOps, networking, cloud tools, and anything else you want under one login.

Sign in with a local username/password or **Azure AD SAML SSO**, group links into sections, add tiles (name, URL, icon), and open them from a single dashboard. The browser still uses one host. Three processes sit behind it:

- **apphub** (`apphub-ui/`) — page, API, Mongo (Atlas or regular), Admin/Viewer checks
- **apphub-auth** — local login and Azure SAML (`/api/login`, `/api/logout`, `/remote/saml`). No Mongo
- **apphub-backup** — AWS, Azure, or GCP upload and restore. No public URL. The app calls it with `BACKUP_SERVICE_TOKEN`

Each image has its own tag file: `apphub-ui/image-tag.txt`, `apphub-auth/image-tag.txt`, `apphub-backup/image-tag.txt`. Azure still assigns `AppHubAdmin` / `AppHubViewer`.

![AppHub dashboard](docs/dashboard.png)

## Run

```bash
cp docker-compose.example.yml docker-compose.yml   # if you do not have one yet
# edit docker-compose.yml with login, Mongo, and SAML values (file is gitignored)
docker compose up -d --build
```

Open http://localhost:8092 or, with Traefik, `https://<host>` (SAML needs HTTPS). Do not commit `docker-compose.yml` or real credentials.

```bash
docker compose down
```

## Config

| Variable | Description |
|----------|-------------|
| `APPHUB_USER` / `APPHUB_PASSWORD` | Local login |
| `ENABLE_SAML` | `true` = Azure AD SAML button on the login page |
| `SAML_IDENTIFIER` / `SAML_REPLY_URL` | App entity ID and ACS (`/remote/saml/metadata`, `/remote/saml/acs`) |
| `SAML_LOGIN_URL` / `MICROSOFT_ENTRA_IDENTIFIER` / `SAML_CERTIFICATE` | Azure IdP login URL, issuer, and signing cert |
| `FRONTEND_URL_SAML` | Public AppHub URL Azure redirects back to |
| `AZURE_APP_ROLE_ADMIN` / `AZURE_APP_ROLE_VIEWER` | Optional. Defaults: `AppHubAdmin` / `AppHubViewer`. Set only if Azure uses different role names |
| `ALLOWED_EMAIL_DOMAINS` / `ALLOWED_ORGANIZATIONS_ID` | Optional SAML filters |
| `SESSION_HTTPS_ONLY` | Login cookie. Default **`true`** (HTTPS). Set **`false`** only if you open AppHub over plain HTTP. Same value on **apphub** and **apphub-auth** |
| `SESSION_SECRET` | Same long random value on **apphub** and **apphub-auth** so the login cookie matches. Auth does not use Mongo |
| `USE_MONGODB` | App pod only. `true` = Mongo, `false` = local JSON |
| `MONGO_HOST` | App pod only. Atlas host (`*.mongodb.net`) or regular Mongo (`mongo`) |
| `MONGO_DB` | Database name |
| `MONGO_URI` | Optional full URI |
| `MONGO_INITDB_ROOT_USERNAME` / `MONGO_INITDB_ROOT_PASSWORD` | Mongo credentials |
| `aws` / `azure` / `gcp` | `true` = enable Backup/Restore for that provider. Default `false`. If more than one is true: AWS → Azure → GCP |
| `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` / `BUCKET_NAME` | Bucket required when `aws=true`. Keys: both or neither (neither = IAM). Partial keys fail as `s3_client_error` |
| `AZURE_STORAGE_ACCOUNT` / `AZURE_STORAGE_CONTAINER` | Required when `azure=true` |
| `AZURE_TENANT_ID` / `AZURE_CLIENT_ID` / `AZURE_CLIENT_SECRET` | Optional. If empty, use Azure managed identity (`DefaultAzureCredential`) |
| `GCP_BUCKET_NAME` / `GCP_APPLICATION_CREDENTIALS` | Bucket required when `gcp=true`. Creds: JSON file path, raw JSON, or empty for GKE/ADC default |
| `TZ` | Timezone |

SAML SSO users must be assigned **AppHubAdmin** (full access) or **AppHubViewer** (read-only) in the Azure Enterprise App. Put the certificate and other secrets only in `docker-compose.yml`.

## What you get

- Local login and Azure AD SAML SSO (`LOG IN VIA AZURE`)
- Azure app roles: AppHubAdmin / AppHubViewer
- Sections (tabs) for grouping apps — create, rename, delete
- Apps with custom icons (upload or URL)
- Search, dark mode, idle logout
- MongoDB Atlas, local Mongo, or file storage
- Optional AWS / Azure / GCP backup and restore (`aws` / `azure` / `gcp`) to `apphub/apps.json`

Default sections: DevOps-Tools, Networking-Tools, Clouds.

## API

Session cookie after `POST /api/login` or SAML ACS. Main routes: `/api/me`, `/api/apps`, `/api/apps/backup`, `/api/apps/restore`, `/api/sections`, `/api/icons/{filename}`. SAML: `/remote/saml/login`, `/remote/saml/acs`, `/remote/saml/metadata`.
