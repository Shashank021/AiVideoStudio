# AI Video Studio — Cloud-First Installation & Setup Guide

## 1. What Runs Where

- **Your Computer (Thin Client)**: Runs only a modern web browser (and optionally the Next.js frontend during development). **You do NOT need to install Ollama, ComfyUI, FFmpeg, CUDA, Redis, PostgreSQL, or AI models.**
- **Cloud Services**:
  - **Database & Storage**: Supabase (PostgreSQL + Object Storage)
  - **Backend API**: FastAPI (deployed to cloud or run as a lightweight API gateway without heavy AI libraries)
  - **Remote Workers**: Independent cloud workers for AI inference, TTS/STT, and FFmpeg rendering

## 2. Prerequisites on Your Computer

- **Modern Web Browser** (Chrome, Edge, Firefox)
- **Node.js `>= 20`** (Installed: `v24.20.0`) and `npm.cmd` / `pnpm.cmd` (for running/building the Next.js frontend)
- **Git** (Installed: `2.55.0`)
- *(Optional, only if running the lightweight FastAPI gateway locally without AI/FFmpeg)*: Python 3.11+

> **Windows PowerShell Note**: If `npm` or `pnpm` scripts are blocked by PowerShell ExecutionPolicy, use `npm.cmd` and `pnpm.cmd`.

## 3. Cloud Service Setup

### A. Supabase (Database + Object Storage)
1. Create a free project at [supabase.com](https://supabase.com).
2. Copy your **PostgreSQL Connection String** (`DATABASE_URL`) from Project Settings -> Database.
3. Create a private storage bucket (e.g., `ai-video-studio-media`) in Supabase Storage.
4. Copy your `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and `SUPABASE_SERVICE_ROLE_KEY` (backend only).

### B. Free-Tier AI Providers (Optional, Configure in Settings or `.env`)
Configure one or more free-tier API keys in the Backend `.env` or UI Settings:
- `GROQ_API_KEY` (LLM + Whisper STT free tier)
- `GEMINI_API_KEY` (Google AI Studio free tier)
- `HF_API_TOKEN` (Hugging Face Inference API)
- `OPENROUTER_API_KEY` (for `:free` open-weight models)

## 4. Environment Variables

### Frontend (`frontend/.env.local`)
```env
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
NEXT_PUBLIC_WS_URL=ws://localhost:8000/ws
```

### Backend (`backend/.env`)
```env
APP_ENV=development
SECRET_KEY=replace-with-random-secret
ENCRYPTION_KEY=replace-with-fernet-key
DATABASE_URL=postgresql+psycopg://postgres:[PASSWORD]@[HOST]:5432/postgres
SUPABASE_URL=https://[PROJECT].supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
SUPABASE_STORAGE_BUCKET=ai-video-studio-media
```

## 5. Deployment Targets (Separated)

- **Frontend**: Deploy `frontend/` to Vercel / Cloudflare Pages / Netlify.
- **Backend API**: Deploy `backend/` to Render / Fly.io / Railway / Google Cloud Run.
- **Database & Storage**: Managed by Supabase.
- **Remote Workers**: Deploy `workers/` containers independently (CPU workers for research/FFmpeg, optional GPU workers for ComfyUI/video generation).
