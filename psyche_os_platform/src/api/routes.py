from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from ..orchestration.engine import Orchestrator
import orjson
from fastapi import WebSocket, WebSocketDisconnect
from ..memory.cache import EpisodicMemory # Reuse Redis config
from fastapi import Depends, HTTPException
from ..immune.service import ImmuneSystem, SecurityException
from ..immune.auth import verify_jwt, check_rate_limit

router = APIRouter()
orchestrator = Orchestrator()
immune_system = ImmuneSystem()

class ChatRequest(BaseModel):
    message: str
    user_id: str = "anonymous"

@router.post("/chat/stream")
async def stream_chat(payload: ChatRequest, request: Request, user_id = Depends(verify_jwt)):
    """
    Streaming endpoint.
    Client receives tokens as they are generated.
    """
    # 1. Rate Limit Check
    check_rate_limit(payload.user_id)
    
    # 2. Input Guardrails
    try:
        await immune_system.scan_input(payload.message)
    except SecurityException as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    async def event_generator():
        stream = await orchestrator.process_request(payload.message, payload.user_id, persona_name=payload.persona, request_obj=request)
        async for token in stream:
            data_bytes = orjson.dumps({"token": token})
            yield b"data: " + data_bytes + b"\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@router.websocket("/ws/notifications/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    await websocket.accept()
    
    redis = EpisodicMemory().redis # Reuse existing async redis client
    pubsub = redis.pubsub()
    await pubsub.subscribe(f"user_events:{user_id}")

    try:
        async for message in pubsub.listen():
            if message["type"] == "message":
                # Forward Redis msg -> WebSocket
                await websocket.send_text(message["data"])
    except WebSocketDisconnect:
        await pubsub.unsubscribe()
        print(f"User {user_id} disconnected")

@router.get("/health")
def health_check():
    return {"status": "healthy", "service": "Psyche-OS Gateway"}