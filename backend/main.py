import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import base64
import numpy as np
import cv2
import json
from collections import deque

from ml_analyzer import (
    analyze_facial_emotion,
    analyze_speech_emotion_mock,
    generate_llm_response,
    log_to_database,
)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []
        self.emotion_history = deque(maxlen=15)
        self.last_response_time = asyncio.get_event_loop().time()
        self.response_cooldown = 20

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        self.emotion_history.clear()
        self.last_response_time = asyncio.get_event_loop().time()

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    def should_trigger_response(self, current_emotion: str) -> bool:
        self.emotion_history.append(current_emotion)
        negative_emotions = ["sad", "angry", "fear", "stressed"]
        if current_emotion not in negative_emotions:
            return False

        negative_count = sum(1 for emo in self.emotion_history if emo in negative_emotions)
        if negative_count < 5:
            return False

        current_time = asyncio.get_event_loop().time()
        if (current_time - self.last_response_time) < self.response_cooldown:
            return False

        self.last_response_time = current_time
        self.emotion_history.clear()
        return True

manager = ConnectionManager()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            data = json.loads(data)

            facial_result = None
            speech_result = None
            aura_response = ""

            # **NEW:** Get the context from the frontend
            context = data.get("context", "normal") 

            if 'video' in data:
                frame_data = data['video']
                header, encoded = frame_data.split(",", 1)

                if encoded:
                    decoded_frame = base64.b64decode(encoded)
                    nparr = np.frombuffer(decoded_frame, np.uint8)
                    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

                    if frame is not None:
                        facial_result = analyze_facial_emotion(frame)

                        if facial_result:
                            final_emotion = facial_result.get("emotion", "neutral")
                            if final_emotion == 'fear':
                                final_emotion = 'stressed'
                            facial_result['emotion'] = final_emotion

                            final_confidence = facial_result.get("confidence", 0.0)

                            if manager.should_trigger_response(final_emotion):
                                # **NEW:** Pass both emotion and context to the LLM
                                aura_response = generate_llm_response(final_emotion, context)
                                if aura_response:
                                    log_to_database(final_emotion, final_confidence, aura_response)

            if 'audio' in data:
                decoded_audio = base64.b64decode(data['audio'])
                audio_array = np.frombuffer(decoded_audio, dtype=np.float32)
                speech_result = analyze_speech_emotion_mock(audio_array)

            # **NEW:** Handle manual context triggers that don't need emotion
            if context in ["fatigue", "headache"] and (asyncio.get_event_loop().time() - manager.last_response_time) > manager.response_cooldown:
                 aura_response = generate_llm_response(context, context) # Pass context as emotion trigger
                 manager.last_response_time = asyncio.get_event_loop().time()

            response_payload = {
                "facial_emotion": facial_result,
                "speech_emotion": speech_result,
                "aura_response": aura_response,
            }
            await websocket.send_text(json.dumps(response_payload))

    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print("INFO:     connection closed")
    except Exception as e:
        print(f"An error occurred in websocket: {e}")
        manager.disconnect(websocket)