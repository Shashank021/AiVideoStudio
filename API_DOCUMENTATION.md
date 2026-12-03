# AI Video Studio — API Documentation (v1)

Base URL: `/api/v1`

## Authentication (`/auth`)
- `POST /api/v1/auth/register` — Register a new user and return a JWT bearer token.
- `POST /api/v1/auth/login` — Authenticate with email/password and return a JWT bearer token.
- `GET /api/v1/auth/me` — Return the authenticated user profile.

## Projects (`/projects`)
- `GET /api/v1/projects` — List projects owned by the authenticated user (`include_archived`, `search`).
- `POST /api/v1/projects` — Create a new isolated project and default `ProjectSettings`.
- `GET /api/v1/projects/{project_id}` — Get a project (owner-only).
- `PUT /api/v1/projects/{project_id}` — Update project metadata or archive state.
- `PUT /api/v1/projects/{project_id}/settings` — Update project workflow & provider preferences.
- `DELETE /api/v1/projects/{project_id}` — Delete a project and its isolated records.

## Media & Signed Object Storage (`/media`)
- `GET /api/v1/media/project/{project_id}` — List project media assets with short-lived signed download URLs.
- `POST /api/v1/media/upload-url` — Validate file extension, MIME type, and size; create `MediaAsset` (`pending`) and return a Supabase Storage signed upload URL.
- `POST /api/v1/media/{media_id}/complete` — Mark upload complete (`ready`).

## System & Provider Registry (`/system`)
- `GET /api/v1/system/health` — Live backend, database (`supabase_postgresql` vs `sqlite_dev_fallback`), storage, and provider counts.
- `GET /api/v1/system/providers` — List all registered cloud AI and remote worker providers with tier, auth status, limits, cost info, and operational status.
- `GET /api/v1/system/dashboard` — Authenticated user metrics, notifications, and recent system events.
- `GET /api/v1/system/events` — Recent system audit events.

## WebSocket
- `WS /ws` — Live channel for workflow and remote worker status updates.
