# AI Video Studio — Cloud-First Development Plan

## Phase 0: Environment & Pivot Assessment (Completed)

- Inspected user hardware: ASUS VivoBook X515JA, Intel i5-1035G1, 8 GB RAM, Intel UHD Graphics, Windows 11.
- Confirmed local machine is unsuitable for local AI inference or FFmpeg video rendering.
- Redesigned architecture to **Cloud-First, Remote-Processing**: user's computer runs only the browser and lightweight Next.js frontend. Zero local AI, FFmpeg, Redis, or PostgreSQL installation required.

## Phase 1: Cloud-Ready Foundation

**Goal**: Working Next.js frontend + FastAPI backend connected to Supabase PostgreSQL & Supabase Storage (with a clean SQLAlchemy config that can also run schema tests in CI), authentication, project CRUD, dashboard, and system health.
- **Backend**:
  - FastAPI app with `/api/v1/*` routers and WebSocket `/ws`.
  - Supabase PostgreSQL connection via SQLAlchemy 2.x + Alembic migrations (UUID PKs, project isolation).
  - Auth (JWT, password hashing) and Project CRUD + Project Settings.
  - Supabase Storage signed-URL broker (`upload-url`, `complete`, `download-url`) with file validation & size limits.
  - Model-Provider Registry skeleton (`/api/v1/providers`) reporting real provider status, limits, cost tier, and capabilities.
- **Frontend**:
  - Next.js (App Router, TypeScript, Tailwind CSS, Lucide icons) dark-first SaaS UI.
  - 9-section navigation: Dashboard, Projects, Video Studio, AI Agents, Research Library, Media Library, Publishing, System Monitor, Settings.
  - Auth screens, Project creation/editing/archiving/deletion, Media Library with direct signed-URL upload progress, Provider Registry status view.
- **Verification**: Run frontend, verify backend API & DB persistence, test project CRUD, auth, and storage URL flow.

## Phase 2: Remote AI & Provider Registry

**Goal**: Pluggable remote LLM providers with strict free-tier/cost governance and `BaseAgent` execution.
- Implement `ProviderRegistry` adapters for free-tier / open-weight hosted APIs (e.g., Groq, Hugging Face Inference, Google AI Studio free tier, OpenRouter free models, or user-configured remote endpoint).
- Enforce quota tracking, `quota_exceeded` / `offline` detection, and **no silent fallback to paid providers**.
- Implement `BaseAgent`, persistent `AgentExecution` logs, and Settings UI for configuring API keys/endpoints and testing live remote inference.

## Phase 3: Remote Analysis & Research Workers

**Goal**: Reference video ingestion, remote transcription, and grounded research.
- URL validation + signed-URL video upload to Supabase Storage.
- Remote Video Analysis Worker (cloud metadata + remote STT/Whisper API).
- Agent 1 (Video Analysis), Agent 2 (Research with pluggable free search + dated citations), Agent 3 (Trend Intelligence).
- Research Library UI & live WebSocket progress updates.

## Phase 4: Content Strategy & Scriptwriting

**Goal**: LangGraph workflow with human-in-the-loop checkpoints.
- Agent 4 (Content Strategy — 5+ concepts) and Agent 5 (Scriptwriting — scene-by-scene breakdown).
- Persistent LangGraph checkpoints in Supabase PostgreSQL.
- Video Studio step-by-step UI for idea selection, format/orientation/duration config, script editing, and approval gates.

## Phase 5: Remote Video Production Workers

**Goal**: Asynchronous remote rendering and optional GPU media generation.
- Independent remote worker interfaces: Image Generation, Video Generation (optional GPU), Voice Generation (remote TTS), and Video Rendering (remote FFmpeg worker reading/writing via signed URLs).
- `WAITING_FOR_RESOURCES` handling when a remote GPU/FFmpeg worker is offline, preserving checkpoints.
- Video Preview screen streaming from signed object-storage URLs (browser only plays the video).

## Phase 6: Remote Quality Assurance

**Goal**: Automated remote inspection before user approval.
- Remote QA Worker running FFprobe/FFmpeg checks (integrity, A/V sync, black frames, silence, clipping, subtitles).
- Agent 7 (Video QA) generating structured QA reports (`Critical`/`Major`/`Minor`/`Informational`), bounded retries, and user notifications.

## Phase 7: Publishing & Metadata

**Goal**: Thumbnail/metadata generation and gated official publishing.
- Agent 8 (Thumbnail & Metadata) and Agent 9 (Publishing: YouTube Data API v3 & Instagram Graph API).
- Encrypted OAuth token storage, explicit publishing approval gate, Publishing screen & history.

## Phase 8: Supervisor & Autonomous Operations

**Goal**: Cloud-wide observability and safe self-healing.
- Agent 10 (Supervisor) monitoring remote worker heartbeats, provider quotas, job queues, and error logs.
- Safe checkpoint recovery, temporary storage cleanup, and workflow analytics.
