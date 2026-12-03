# Cloud Provider & Hardware Compatibility Report

## 1. User Client Machine (Thin Client Only)

| Component | Inspected Specification | Role in Cloud-First Architecture |
| :--- | :--- | :--- |
| **System** | ASUSTeK VivoBook X515JA (Win 11 Home) | Browser & lightweight UI client only |
| **CPU** | Intel Core i5-1035G1 (4C/8T) | Sufficient for browser, Next.js dev UI, video playback |
| **RAM** | 8 GB (`7.74 GiB` usable) | **No local AI or FFmpeg rendering allowed** |
| **GPU** | Intel UHD Graphics (no CUDA) | Hardware video decoding in browser only |
| **Local Tools Needed** | Node.js `v24.20.0` (already installed), Modern Browser | No Ollama, ComfyUI, FFmpeg, CUDA, Redis, or Postgres needed locally |

## 2. Cloud Compute & AI Provider Strategy (Free-First, Replaceable)

All heavy AI inference and media processing run remotely. No provider is hardcoded, and **no free tier is assumed to be unlimited**.

### A. Hosted Open-Weight / Free-Tier LLM Providers (Pluggable)
| Provider | Tier | Capabilities | Known Limits / Notes |
| :--- | :--- | :--- | :--- |
| **Groq** | Free tier / Paid | Fast LLM inference (Llama, Qwen, Mixtral), Whisper STT | Rate-limited (RPM/RPD/TPM); requires free API key |
| **Google AI Studio (Gemini)** | Free tier / Paid | Long-context LLM, multimodal video/image analysis | Rate-limited per minute/day; requires free API key |
| **Hugging Face Inference** | Free tier / PRO | Open-weight LLMs, Whisper, TTS, Text-to-Image | Strict rate/queue limits on free tier |
| **OpenRouter (`:free` models)** | Free tier / Paid | Unified gateway to free open-weight models | Daily request caps on `:free` routes |
| **Cloudflare Workers AI** | Free tier | Lightweight open-weight LLMs & embeddings | 10,000 Neurons/day free tier |
| **Self-Hosted Remote GPU** | Optional | Ollama / vLLM / ComfyUI on user's future GPU/cloud VM | Zero API cost; user pays only for their own compute |

### B. Remote Video, Image, Audio & FFmpeg Workers
- **Database & Object Storage**: **Supabase** (Free tier: 500 MB PostgreSQL, 1 GB Storage — upgradeable or swappable with S3/R2).
- **Remote FFmpeg & Render Worker**: Containerized Python + FFmpeg worker deployed on a free/low-cost cloud container host (e.g., Render, Fly.io, Railway, Cloud Run, or user VPS).
- **Remote Image/Video Generation**: Optional remote GPU worker (ComfyUI on RunPod/Modal/Colab) or free-tier hosted image APIs. If offline or out of quota, jobs pause in `WAITING_FOR_RESOURCES` without crashing the app.

## 3. Quota & Failure Governance Rules
1. Every provider in the `ProviderRegistry` must declare its cost tier (`free`, `self_hosted`, `paid`) and current limits.
2. When a free provider hits its quota, requests stop immediately and the user is notified.
3. The system may suggest another configured **free** provider, but **never silently switches to a paid provider**.
