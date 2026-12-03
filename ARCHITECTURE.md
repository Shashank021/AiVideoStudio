# AI Video Studio — Cloud-First System Architecture

## 1. Overview

**AI Video Studio** is a **cloud-first, remote-processing**, modular multi-agent AI video production platform.

The user's local machine (e.g., an 8 GB RAM laptop with Intel integrated graphics) acts strictly as a **thin client** running a modern web browser (and optionally the Next.js UI). **Zero local AI inference, zero local video rendering, and zero local media processing** are performed on the user's computer.

## 2. Core Design Principles

1. **Zero Heavy Local Dependencies**: The user's machine never requires Ollama, ComfyUI, CUDA, FFmpeg, Whisper, Piper, Redis, PostgreSQL, or large model weights.
2. **Cloud-First & Free-Tier-First**: Prefer free/open-source software, free service tiers, self-hostable cloud workers, and open-weight hosted models. Never assume unlimited free GPU compute.
3. **Strict Cost & Provider Governance**:
   - Never hardcode an external AI provider.
   - All AI and media services are registered in a **Model-Provider Registry**.
   - Every provider reports availability, auth requirements, known usage limits, known cost, capabilities, max input/output sizes, and live operational status.
   - **Never silently switch to a paid provider** when a free provider is unavailable or hits its quota.
4. **Resilient Remote Worker Architecture**: Heavy tasks run asynchronously on independent remote workers communicating through persistent job records in Supabase PostgreSQL. If a GPU worker is offline or a quota is exhausted, the job transitions to `WAITING_FOR_RESOURCES`, preserves its LangGraph checkpoint, and notifies the user without crashing the platform.
5. **Project-Level Data Isolation & Security**: Every project has isolated brand guidelines, assets, research, scripts, media, and publishing records enforced via project-scoped permissions and signed object-storage URLs.

## 3. High-Level Cloud Architecture

```
+-------------------------------------------------------------------+
|               User's Computer (Thin Browser Client)               |
|  Modern Browser: Next.js UI, Video Previews, Approvals,           |
|  Project Management, Direct Signed-URL Media Uploads              |
+---------------------------------+---------------------------------+
                                  | HTTPS (REST /api/v1/* + WSS /ws)
+---------------------------------v---------------------------------+
|                   Cloud Backend API (FastAPI)                     |
|  Auth | Project CRUD | Provider Registry | LangGraph Orchestrator |
|  Signed URL Broker | WebSocket Hub | Job Dispatcher               |
+--------+------------------------+------------------------+--------+
         |                        |                        |
         v                        v                        v
+-----------------+    +--------------------+    +------------------+
| Supabase        |    | Supabase Storage / |    | Remote AI &      |
| PostgreSQL      |    | S3-Compatible Obj  |    | Media Workers    |
| (State, Jobs,   |    | (Signed Upload /   |    | (8 Independent   |
|  Checkpoints,   |    |  Download URLs)    |    |  Cloud Workers)  |
|  Audit Logs)    |    +--------------------+    +------------------+
+-----------------+
```

## 4. Separated Deployment Components

Each layer is independently deployable and scalable:

| Component | Technology | Deployment Target | Notes |
| :--- | :--- | :--- | :--- |
| **Frontend** | Next.js, React, TypeScript, Tailwind CSS | Vercel / Cloudflare Pages / Netlify (or local `next dev` UI) | Runs in user's browser only |
| **Backend API** | Python FastAPI, Pydantic, SQLAlchemy | Render / Fly.io / Railway / Cloud Run | Stateless API & orchestrator; no FFmpeg/AI |
| **Database** | Supabase PostgreSQL (+ Alembic) | Supabase Cloud (Free tier or self-hosted) | Persistent state, checkpoints, job queue |
| **Object Storage** | Supabase Storage (or S3-compatible R2/B2) | Supabase Storage | Videos, thumbnails, scripts, brand assets |
| **Agent Orchestrator** | LangGraph + Persistent Job Queue | Backend / Worker Service | Checkpointed multi-agent state machine |
| **Remote Workers** | Python Worker Services (8 specialized) | Cloud CPU/GPU instances (Modal, HF, RunPod, Colab, VPS) | Optional GPU workers; platform stays usable when offline |

## 5. Model-Provider Registry

All AI models (LLM, STT, TTS, Image, Video) sit behind a unified `ProviderRegistry` contract. Each registered provider exposes:
- `provider_id`, `name`, `tier` (`free` | `self_hosted` | `paid`)
- `is_available`, `operational_status` (`online` | `degraded` | `quota_exceeded` | `offline`)
- `requires_auth`, `auth_configured`
- `usage_limits` (RPM/RPD/credits where known) and `cost_info`
- `capabilities` (e.g., `llm_json`, `vision`, `stt`, `tts`, `text_to_image`, `image_to_video`)
- `max_input_size`, `max_output_size`

If a free provider fails or hits quota:
1. New requests to that provider are paused.
2. The error/limitation is surfaced to the user in the UI.
3. Another explicitly configured **free** provider may be offered or selected; **paid providers are never auto-selected without explicit user approval**.

## 6. Independent Remote Cloud Workers

Eight decoupled worker interfaces communicate via persistent database job records (and optional queue):

1. **Video Analysis Worker**: Remote metadata extraction, caption retrieval, cloud STT transcription, scene/hook analysis.
2. **Research Worker**: Pluggable web search providers, authoritative source verification, dated citations.
3. **Trend Discovery Worker**: Live trend signals separated from AI-generated predictions.
4. **Image Generation Worker**: Remote open-weight image APIs or optional remote ComfyUI GPU worker.
5. **Video Generation Worker**: Optional remote GPU video generation (gracefully transitions to `WAITING_FOR_RESOURCES` if offline).
6. **Voice Generation Worker**: Remote TTS synthesis (open-weight/free-tier TTS or remote Piper worker).
7. **Video Rendering Worker**: Remote FFmpeg worker assembling scenes, audio, transitions, and subtitles (16:9 `1920x1080` and 9:16 `1080x1920`) directly from/to object storage.
8. **Quality Inspection Worker**: Remote FFprobe/FFmpeg integrity, sync, black-frame, silence, clipping, and subtitle QA checks.

The frontend never blocks synchronously on any worker; all progress streams over WebSockets (`/ws`) backed by persistent job states.

## 7. Large Media & Object Storage Flow

1. Frontend requests a **signed upload URL** from FastAPI (`POST /api/v1/media/upload-url`) with file metadata (name, MIME type, byte size).
2. FastAPI validates extension, MIME type, size limit, and project permissions, creates a `MediaAsset` record (`pending`), and returns a short-lived signed URL.
3. Browser uploads directly to Supabase Storage / S3 with real upload progress.
4. Browser confirms upload (`POST /api/v1/media/{id}/complete`); FastAPI marks the asset `ready`.
5. Remote workers and browser video players read/write via **signed download/upload URLs**—large binary files never pass through PostgreSQL queries.
6. Temporary render artifacts are automatically cleaned up by lifecycle/cleanup tasks; approved assets maintain version history.

## 8. Multi-Agent System & Workflow State Machine

Ten specialized agents inherit from `BaseAgent` and execute via LangGraph with persistent checkpoints in Supabase PostgreSQL:
- **Agents 1–5**: Video Analysis, Research, Trend Intelligence, Content Strategy, Scriptwriting.
- **Agents 6–10**: Video Production, Video QA, Thumbnail & Metadata, Publishing (YouTube Data API / Instagram Graph API), Supervisor.

**Workflow States**:
`CREATED` -> `QUEUED` -> `ANALYZING` -> `RESEARCHING` -> `STRATEGY_READY` -> `AWAITING_IDEA_APPROVAL` -> `SCRIPTING` -> `AWAITING_SCRIPT_APPROVAL` -> `GENERATING` -> `RENDERING` -> `QUALITY_CHECK` -> (`RETRYING`) -> `AWAITING_VIDEO_APPROVAL` -> `GENERATING_METADATA` -> `AWAITING_PUBLISH_APPROVAL` -> `PUBLISHING` -> `COMPLETED`

Additional operational states:
- `WAITING_FOR_RESOURCES` (remote GPU/render worker offline or free quota exhausted; checkpoint preserved)
- `NEEDS_ATTENTION` / `FAILED` / `CANCELLED`

## 9. Security Model

- Password hashing, JWT/session auth, CSRF protection, strict Pydantic validation.
- Signed object storage URLs with project-level access control and size/MIME enforcement.
- Encrypted social OAuth tokens (`Fernet`) and environment-based secrets (never exposed to frontend).
- Untrusted external content (transcripts, web research, LLM outputs) is sanitized and never passed to shell execution.
