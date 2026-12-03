from typing import Any, Optional
import json
import httpx

from app.core.config import settings
from app.providers.registry import provider_registry


class ProviderUnavailableError(RuntimeError):
    def __init__(self, provider_id: str, reason: str, fallback_id: Optional[str] = None):
        self.provider_id = provider_id
        self.reason = reason
        self.fallback_id = fallback_id
        super().__init__(reason)


async def generate_text(
    prompt: str,
    system_prompt: str = "You are a helpful AI assistant.",
    provider_id: str = "groq",
    model: Optional[str] = None,
    json_mode: bool = False,
) -> dict[str, Any]:
    """Execute a real remote LLM call via the configured free-tier provider.

    Never fabricates responses and never silently switches to a paid provider.
    """
    info = provider_registry.get_provider(provider_id)
    if not info:
        raise ProviderUnavailableError(provider_id, f"Unknown provider '{provider_id}'.")
    if not info.is_available:
        fallback = provider_registry.select_free_fallback("llm", exclude={provider_id})
        msg = (
            f"Provider '{info.name}' is {info.operational_status.value}. "
            + (
                f"Configured free fallback available: '{fallback.provider_id}'."
                if fallback
                else "Configure a free-tier API key in backend/.env (GROQ_API_KEY, GEMINI_API_KEY, or OPENROUTER_API_KEY)."
            )
        )
        raise ProviderUnavailableError(provider_id, msg, fallback.provider_id if fallback else None)

    async with httpx.AsyncClient(timeout=45.0) as client:
        if provider_id == "groq":
            url = "https://api.groq.com/openai/v1/chat/completions"
            headers = {"Authorization": f"Bearer {settings.GROQ_API_KEY}", "Content-Type": "application/json"}
            body: dict[str, Any] = {
                "model": model or "llama-3.1-8b-instant",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.4,
            }
            if json_mode:
                body["response_format"] = {"type": "json_object"}
            resp = await client.post(url, headers=headers, json=body)
            _check_quota_and_status(provider_id, resp)
            data = resp.json()
            text = data["choices"][0]["message"]["content"]
            return {"provider_id": provider_id, "model": body["model"], "text": text}

        if provider_id == "gemini":
            chosen_model = model or "gemini-2.0-flash"
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/{chosen_model}:generateContent"
                f"?key={settings.GEMINI_API_KEY}"
            )
            body = {
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"parts": [{"text": prompt}]}],
            }
            if json_mode:
                body["generationConfig"] = {"responseMimeType": "application/json"}
            resp = await client.post(url, json=body)
            _check_quota_and_status(provider_id, resp)
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return {"provider_id": provider_id, "model": chosen_model, "text": text}

        if provider_id == "openrouter_free":
            chosen_model = model or "meta-llama/llama-3.2-3b-instruct:free"
            if not chosen_model.endswith(":free"):
                raise ProviderUnavailableError(
                    provider_id,
                    "Only ':free' models are permitted on OpenRouter without explicit paid approval.",
                )
            url = "https://openrouter.ai/api/v1/chat/completions"
            headers = {"Authorization": f"Bearer {settings.OPENROUTER_API_KEY}", "Content-Type": "application/json"}
            body = {
                "model": chosen_model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
            }
            resp = await client.post(url, headers=headers, json=body)
            _check_quota_and_status(provider_id, resp)
            data = resp.json()
            text = data["choices"][0]["message"]["content"]
            return {"provider_id": provider_id, "model": chosen_model, "text": text}

        if provider_id == "cloudflare_ai":
            chosen_model = model or "@cf/meta/llama-3.1-8b-instruct"
            url = (
                f"https://api.cloudflare.com/client/v4/accounts/{settings.CLOUDFLARE_ACCOUNT_ID}"
                f"/ai/run/{chosen_model}"
            )
            headers = {"Authorization": f"Bearer {settings.CLOUDFLARE_API_TOKEN}"}
            body = {
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ]
            }
            resp = await client.post(url, headers=headers, json=body)
            _check_quota_and_status(provider_id, resp)
            data = resp.json()
            text = data.get("result", {}).get("response", "")
            return {"provider_id": provider_id, "model": chosen_model, "text": text}

    raise ProviderUnavailableError(provider_id, f"LLM adapter not implemented for '{provider_id}'.")


def _check_quota_and_status(provider_id: str, resp: httpx.Response) -> None:
    if resp.status_code == 429:
        provider_registry.mark_quota_exceeded(provider_id)
        fallback = provider_registry.select_free_fallback("llm", exclude={provider_id})
        raise ProviderUnavailableError(
            provider_id,
            f"Free quota / rate limit reached for '{provider_id}' (HTTP 429). Requests paused.",
            fallback.provider_id if fallback else None,
        )
    resp.raise_for_status()


def parse_json_safe(raw_text: str) -> dict[str, Any]:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.startswith("json"):
            cleaned = cleaned[4:].strip()
    return json.loads(cleaned)
