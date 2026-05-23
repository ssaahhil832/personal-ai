import json
import asyncio
from typing import Set

from fastapi import WebSocket, WebSocketDisconnect
from app.utils.logger import aura_logger


class ConnectionManager:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()
        self.logger = aura_logger

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)
        self.logger.info(f"WebSocket connected: {id(websocket)}")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)
        self.logger.info(f"WebSocket disconnected: {id(websocket)}")

    async def broadcast(self, message: dict):
        dead = set()
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                dead.add(connection)
        self.active_connections -= dead

    async def send_personal(self, message: dict, websocket: WebSocket):
        try:
            await websocket.send_json(message)
        except Exception as e:
            self.logger.error(f"Send failed: {e}")


manager = ConnectionManager()


async def websocket_handler(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        await websocket.send_json({
            "type": "connected",
            "payload": {"message": "AURA assistant connected"},
        })

        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
            except json.JSONDecodeError:
                message = {"type": "text", "payload": {"text": data}}

            msg_type = message.get("type", "unknown")
            payload = message.get("payload", {})

            if msg_type == "command":
                orchestrator = websocket.app.state.orchestrator
                text = payload.get("text", "")
                result = await orchestrator.process_text_command(text)
                await manager.send_personal(result, websocket)

            elif msg_type == "ping":
                await manager.send_personal(
                    {"type": "pong", "payload": {"timestamp": __import__("datetime").datetime.now().isoformat()}},
                    websocket,
                )

            elif msg_type == "voice_data":
                orchestrator = websocket.app.state.orchestrator
                audio_b64 = payload.get("audio", "")
                if audio_b64 and orchestrator.stt:
                    import base64
                    audio_bytes = base64.b64decode(audio_b64)
                    text = await orchestrator.stt.transcribe(audio_bytes)
                    if text:
                        result = await orchestrator.process_text_command(text)
                        await manager.send_personal(result, websocket)
                        if orchestrator.tts and result.get("result"):
                            await orchestrator.tts.speak(result["result"])

    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        aura_logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)
