from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel

from app.core.config import settings


class ProviderTier(str, Enum):
    FREE = "free"
    SELF_HOSTED = "self_hosted"
    PAID = "paid"


class OperationalStatus(str, Enum):
    ONLINE = "online"
    DEGRADED = "degraded"
    QUOTA_EXCEEDED = "quota_exceeded"
    OFFLINE = "offline"
    UNCONFIGURED = "unconfigured"


class ProviderInfo(BaseModel):
    provider_id: str
    name: str
    category: str  # llm, stt, tts, image, video, render
    tier: ProviderTier
    is_available: bool
    requires_auth: bool
    auth_configured: bool
    usage_limits: dict[str, Any]
    cost_info: str
    capabilities: list[str]
    max_input_size: str
    max_output_size: str
    operational_status: OperationalStatus
    notes: str = ""


class ProviderRegistry:
    """Central registry of replaceable cloud AI and remote worker providers.

    Enforces free-first governance: never silently falls back to a paid provider.
    """

    def __init__(self) -> None:
        self._quota_exhausted: set[str] = set()

    def mark_quota_exceeded(self, provider_id: str) -> None:
        self._quota_exhausted.add(provider_id)

    def reset_quota_flag(self, provider_id: str) -> None:
        self._quota_exhausted.discard(provider_id)

    def _status_for_key(self, provider_id: str, has_key: bool) -> tuple[bool, OperationalStatus]:
        if provider_id in self._quota_exhausted:
            return False, OperationalStatus.QUOTA_EXCEEDED
        if not has_key:
            return False, OperationalStatus.UNCONFIGURED
        return True, OperationalStatus.ONLINE

    def list_providers(self) -> list[ProviderInfo]:
        groq_ok, groq_status = self._status_for_key("groq", bool(settings.GROQ_API_KEY.strip()))
        gemini_ok, gemini_status = self._status_for_key("gemini", bool(settings.GEMINI_API_KEY.strip()))
        hf_ok, hf_status = self._status_for_key("hf_inference", bool(settings.HF_API_TOKEN.strip()))
        or_ok, or_status = self._status_for_key("openrouter_free", bool(settings.OPENROUTER_API_KEY.strip()))
        cf_ok, cf_status = self._status_for_key(
            "cloudflare_ai",
            bool(settings.CLOUDFLARE_ACCOUNT_ID.strip() and settings.CLOUDFLARE_API_TOKEN.strip()),
        )

        return [
            ProviderInfo(
                provider_id="code_template",
                name="Programmatic Code-Driven Engine (Zero API Keys)",
                category="llm",
                tier=ProviderTier.FREE,
                is_available=True,
                requires_auth=False,
                auth_configured=True,
                usage_limits={"note": "Unlimited local/browser-safe deterministic generation"},
                cost_info="Free ($0) · No API key required",
                capabilities=["code_strategy", "code_script", "browser_canvas_video"],
                max_input_size="100k chars",
                max_output_size="Structured scenes",
                operational_status=OperationalStatus.ONLINE,
                notes="Produces deterministic, research-backed scripts and motion-graphics videos without any AI API key.",
            ),
            ProviderInfo(
                provider_id="groq",
                name="Groq Cloud (Open-Weight LLMs & Whisper)",
                category="llm",
                tier=ProviderTier.FREE,
                is_available=groq_ok,
                requires_auth=True,
                auth_configured=bool(settings.GROQ_API_KEY.strip()),
                usage_limits={"rpm": 30, "rpd": 14400, "note": "Free tier rate-limited; not unlimited"},
                cost_info="Free tier ($0); optional paid tier not auto-enabled",
                capabilities=["llm_chat", "llm_json", "stt_whisper"],
                max_input_size="128k tokens / 25 MB audio",
                max_output_size="8k tokens",
                operational_status=groq_status,
            ),
            ProviderInfo(
                provider_id="gemini",
                name="Google AI Studio (Gemini Free Tier)",
                category="llm",
                tier=ProviderTier.FREE,
                is_available=gemini_ok,
                requires_auth=True,
                auth_configured=bool(settings.GEMINI_API_KEY.strip()),
                usage_limits={"rpm": 15, "rpd": 1500, "note": "Free tier rate-limited"},
                cost_info="Free tier ($0); paid billing not auto-enabled",
                capabilities=["llm_chat", "llm_json", "multimodal_video", "vision"],
                max_input_size="1M tokens",
                max_output_size="8k tokens",
                operational_status=gemini_status,
            ),
            ProviderInfo(
                provider_id="hf_inference",
                name="Hugging Face Inference API",
                category="image",
                tier=ProviderTier.FREE,
                is_available=hf_ok,
                requires_auth=True,
                auth_configured=bool(settings.HF_API_TOKEN.strip()),
                usage_limits={"note": "Monthly free inference credits; queued under load"},
                cost_info="Free tier ($0) with monthly cap",
                capabilities=["text_to_image", "llm_chat", "tts"],
                max_input_size="4k tokens",
                max_output_size="1024x1024 image",
                operational_status=hf_status,
            ),
            ProviderInfo(
                provider_id="openrouter_free",
                name="OpenRouter (:free Open-Weight Models)",
                category="llm",
                tier=ProviderTier.FREE,
                is_available=or_ok,
                requires_auth=True,
                auth_configured=bool(settings.OPENROUTER_API_KEY.strip()),
                usage_limits={"rpd": 50, "note": "Only :free model routes permitted by default"},
                cost_info="Free ($0) when restricted to :free suffix models",
                capabilities=["llm_chat", "llm_json"],
                max_input_size="32k-128k tokens",
                max_output_size="8k tokens",
                operational_status=or_status,
            ),
            ProviderInfo(
                provider_id="cloudflare_ai",
                name="Cloudflare Workers AI",
                category="llm",
                tier=ProviderTier.FREE,
                is_available=cf_ok,
                requires_auth=True,
                auth_configured=bool(settings.CLOUDFLARE_API_TOKEN.strip()),
                usage_limits={"neurons_per_day": 10000, "note": "Free daily allocation"},
                cost_info="Free tier up to 10,000 Neurons/day",
                capabilities=["llm_chat", "embeddings", "text_to_image"],
                max_input_size="16k tokens",
                max_output_size="4k tokens",
                operational_status=cf_status,
            ),
            ProviderInfo(
                provider_id="remote_ffmpeg_worker",
                name="Remote FFmpeg Render Worker",
                category="render",
                tier=ProviderTier.SELF_HOSTED,
                is_available=False,
                requires_auth=True,
                auth_configured=False,
                usage_limits={"note": "Depends on deployed cloud container"},
                cost_info="Self-hosted (Free/low-cost cloud container)",
                capabilities=["video_render_16_9", "video_render_9_16", "subtitle_burn", "ffprobe_qa"],
                max_input_size="500 MB",
                max_output_size="1920x1080 / 1080x1920 MP4",
                operational_status=OperationalStatus.OFFLINE,
                notes="Remote FFmpeg worker not connected yet (Phase 5).",
            ),
            ProviderInfo(
                provider_id="remote_comfyui_gpu",
                name="Remote ComfyUI GPU Worker (Optional)",
                category="video",
                tier=ProviderTier.SELF_HOSTED,
                is_available=False,
                requires_auth=True,
                auth_configured=False,
                usage_limits={"note": "Optional cloud GPU; jobs pause in WAITING_FOR_RESOURCES if offline"},
                cost_info="Self-hosted / User-provided GPU",
                capabilities=["text_to_image", "image_to_video"],
                max_input_size="1024x1024 image",
                max_output_size="1080p video clip",
                operational_status=OperationalStatus.OFFLINE,
                notes="Optional GPU worker. Platform remains fully usable without it.",
            ),
        ]

    def get_provider(self, provider_id: str) -> Optional[ProviderInfo]:
        return next((p for p in self.list_providers() if p.provider_id == provider_id), None)

    def select_free_fallback(self, category: str, exclude: set[str] | None = None) -> Optional[ProviderInfo]:
        """Return another available FREE or SELF_HOSTED provider; never a PAID provider."""
        excluded = exclude or set()
        for p in self.list_providers():
            if (
                p.category == category
                and p.provider_id not in excluded
                and p.is_available
                and p.tier in (ProviderTier.FREE, ProviderTier.SELF_HOSTED)
            ):
                return p
        return None


provider_registry = ProviderRegistry()
