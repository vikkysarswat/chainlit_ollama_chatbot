import httpx
import asyncio

OLLAMA_URL = "http://localhost:11434"

async def call_llm(system: str, user: str, model="llama3.2:3b", stream=False):
    import json
    import time
    import httpx

    async with httpx.AsyncClient(timeout=210.0) as client:
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user}
            ],
            "stream": stream,
        }
        resp = await client.post(f"http://localhost:11434/v1/chat/completions", json=payload)

        try:
            data = resp.json()
            text = data["choices"][0]["message"]["content"]
        except Exception as e:
            print(f"[ollama_client] ❌ Failed to parse response: {e}")
            print(f"[ollama_client] Raw text: {resp.text[:500]}")
            return ""

        print(f"[ollama_client] ✅ LLM output: {text}")
        return text
