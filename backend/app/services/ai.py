import httpx
from app.core.config import settings
from app.assistants.registry import ASSISTANTS

class AIConfigurationError(RuntimeError):
    pass

async def generate(assistant_key: str, messages: list[dict]) -> str:
    if not settings.openai_api_key:
        raise AIConfigurationError("OPENAI_API_KEY is not configured")
    assistant = ASSISTANTS.get(assistant_key, ASSISTANTS["general"])
    payload = {
        "model": settings.openai_model,
        "temperature": 0.35,
        "messages": [{"role": "system", "content": assistant["prompt"]}] + messages[-20:],
    }
    headers = {"Authorization": f"Bearer {settings.openai_api_key}"}
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            settings.openai_base_url.rstrip("/") + "/chat/completions",
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()
