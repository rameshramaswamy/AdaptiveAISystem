import httpx
import json
import asyncio
from typing import AsyncGenerator, Dict, Any
from ..core.config import settings

class InferenceClient:
    _client = None  # Singleton storage

    def __init__(self, base_url: str):
        self.base_url = base_url
        self.generate_url = f"{base_url}/generate" # Note: Standard TGI/LoRAX endpoint is /generate
        self.stream_url = f"{base_url}/generate_stream"

    @classmethod
    def get_client(cls):
        """
        Reuse the same TCP connection pool across requests.
        """
        if cls._client is None:
            limits = httpx.Limits(max_keepalive_connections=20, max_connections=100)
            cls._client = httpx.AsyncClient(limits=limits, timeout=60.0)
        return cls._client

    async def stream_text(self, prompt: str, request_obj=None, adapters: list = None) -> AsyncGenerator[str, None]:
        """
        Streams tokens from the LoRAX Inference Server.
        """
        payload = {
            "inputs": prompt,
            "parameters": {
                "max_new_tokens": 512,
                "temperature": 0.7,
                "return_full_text": False
            }
        }
        
        # If specific LoRA adapters are requested (Phase 3 feature), add them here
        if adapters:
            payload["parameters"]["adapter_id"] = adapters[0]

        client = self.get_client()
        try:
            async with client.stream("POST", self.generate_url, json=payload, timeout=60.0) as response:
                # OPTIMIZATION: Check status early
                if response.status_code != 200:
                    yield f"[Error: Upstream returned {response.status_code}]"
                    return

                async for line in response.aiter_lines():
                    # OPTIMIZATION: Stop processing if user disconnected
                    if request_obj and await request_obj.is_disconnected():
                        print("🚫 Client disconnected. Aborting generation.")
                        return 
                    if line.startswith("data:"):
                        try:
                            data = json.loads(line[5:])
                            token = data.get("token", {}).get("text", "")
                            if token: yield token
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            yield f"[Error connecting to Inference Engine: {str(e)}]"

    async def generate_text(self, prompt: str, parameters: Dict[str, Any] = None) -> str:
        """
        Non-streaming generation for internal logic (Routing, Summarization).
        """
        if settings.USE_MOCK_INFERENCE:
            await asyncio.sleep(0.1)
            return '{"next_step": "respond", "task_payload": {}}'

        payload = {
            "inputs": prompt,
            "parameters": parameters or {
                "max_new_tokens": 128,
                "temperature": 0.1, # Low temp for deterministic logic
                "return_full_text": False
            }
        }
        
        client = self.get_client()
        try:
            response = await client.post(self.generate_url, json=payload)
            response.raise_for_status()
            data = response.json()
            # TGI/LoRAX format: {'generated_text': '...'}
            return data.get("generated_text", "")
        except Exception as e:
            print(f"❌ Inference Error: {e}")
            return ""

    # Graceful Shutdown Hook
    @classmethod
    async def close(cls):
        if cls._client:
            await cls._client.aclose()
            cls._client = None

# --- Mock Engine for Local Testing (No GPU) ---
class MockInferenceClient:
    async def stream_text(self, prompt: str, adapters: list = None) -> AsyncGenerator[str, None]:
        """
        Simulates token streaming for dev/test environments.
        """
        mock_response = f" [MOCK] AI Response to: '{prompt}'. System is operational."
        tokens = mock_response.split(" ")
        
        for token in tokens:
            await asyncio.sleep(0.1) # Simulate inference latency
            yield token + " "