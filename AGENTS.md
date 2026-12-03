# AI Video Studio — Multi-Agent System

All 10 specialized agents inherit from [`BaseAgent`](file:///c:/Users/shash/Desktop/My%20AI/backend/app/agents/base.py) with persistent `AgentExecution` records in Supabase PostgreSQL (`ai_video_studio.agent_executions`).

1. **Video Analysis Agent** (`agent_1_video_analysis`) — Validates URLs/uploads, fetches public oEmbed metadata, analyzes structure via remote LLM.
2. **Research Agent** (`agent_2_research`) — Queries public sources (Wikipedia, Hacker News Algolia) and stores verifiable URLs & access timestamps.
3. **Trend Intelligence Agent** (`agent_3_trend_intelligence`) — Separates verified live signals from AI angle predictions.
4. **Content Strategy Agent** (`agent_4_content_strategy`) — Generates 5+ distinct video concepts.
5. **Scriptwriting Agent** (`agent_5_scriptwriting`) — Generates scene-by-scene scripts (narration, visual prompts, camera direction, subtitles, CTAs).
6. **Video Production Agent** (`agent_6_video_production`) — Coordinates remote FFmpeg/TTS/GPU workers; pauses in `WAITING_FOR_RESOURCES` if offline.
7. **Video Quality Assurance Agent** (`agent_7_video_qa`) — Inspects integrity, sync, silence, and subtitles; never auto-approves failed/unverified videos.
8. **Thumbnail & Metadata Agent** (`agent_8_thumbnail_metadata`) — Generates 3 thumbnail concepts, YouTube metadata, and Instagram captions/hashtags.
9. **Publishing Agent** (`agent_9_publishing`) — Strictly gated behind explicit approval (`is_approved`) and connected official OAuth accounts.
10. **Supervisor Agent** (`agent_10_supervisor`) — Scans real jobs, agent executions, and provider status; records diagnostic recommendations.
