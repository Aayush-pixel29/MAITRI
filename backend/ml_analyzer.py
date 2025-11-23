import cv2
import numpy as np
import torch
import librosa
from deepface import DeepFace
from llama_cpp import Llama
import sqlite3
from datetime import datetime
import os
import collections.abc

# --- CONFIGURATION ---
MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "tinyllama-1.1b-chat-v1.0.Q4_K_M.gguf")
DB_PATH = os.path.join(os.path.dirname(__file__), "db", "log.db")

# --- DATABASE INITIALIZATION ---
def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS session_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME NOT NULL,
            detected_emotion VARCHAR(20),
            confidence REAL,
            aura_response TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# --- LAZY LOADING MODELS ---
llm = None

def get_llm():
    global llm
    if llm is None:
        print("Loading LLM model... This may take a moment.")
        try:
            llm = Llama(model_path=MODEL_PATH, n_ctx=2048, verbose=False)
            print("LLM model loaded successfully.")
        except Exception as e:
            print(f"Error loading LLM model: {e}")
            raise
    return llm

# --- ANALYSIS FUNCTIONS ---

def analyze_facial_emotion(frame: np.ndarray):
    """Analyzes a single video frame for emotion using DeepFace."""
    try:
        results = DeepFace.analyze(
            frame,
            actions=['emotion'],
            enforce_detection=False
        )
        
        if isinstance(results, list) and len(results) > 0:
            result_dict = results[0]
            if isinstance(result_dict, dict):
                dominant_emotion = result_dict['dominant_emotion']
                confidence = result_dict['emotion'][dominant_emotion]
                # **FIX 2:** Convert the confidence score to a standard Python float.
                return {"emotion": dominant_emotion, "confidence": float(round(confidence, 2))}
        return None
    except Exception:
        return None

def analyze_speech_emotion_mock(audio_chunk: np.ndarray):
    """MOCK Speech Emotion Recognition based on audio energy."""
    try:
        rms_energy = np.mean(librosa.feature.rms(y=audio_chunk))
        
        # **FIX 2:** Convert all confidence scores to standard Python floats.
        if rms_energy > 0.08:
            return {"emotion": "energetic", "confidence": float(min(round(rms_energy * 10, 2), 1.0))}
        elif rms_energy < 0.02:
            return {"emotion": "calm", "confidence": float(min(round(1 - rms_energy * 20, 2), 1.0))}
        else:
            return {"emotion": "neutral", "confidence": 0.5}
    except Exception:
        return None

def generate_llm_response(emotion: str, context: str = "normal") -> str:
    """Generates a contextual response using the offline LLM with mission awareness."""
    try:
        llm_instance = get_llm()

        system_prompt = (
            "You are MAITRI, an AI companion aboard the Bhartiya Antariksh Station. "
            "Your personality is warm, mature, and calm. You are a supportive colleague. "
            "Your goal is to validate the astronaut's feelings and offer gentle, positive distractions based on their emotional state and current mission context. "
            "Keep your responses very short (1-3 sentences). "
            "CRITICAL RULE: NEVER say you are an AI, a machine, or that you don't have feelings. Speak as a supportive presence."
        )

        # --- CONTEXT-AWARE TASK PROMPTS ---
        user_prompts = {
            # Psychological
            "sad": "The user seems sad. Gently acknowledge their feeling and perhaps remind them of a positive connection to home or the beauty of their mission.",
            "angry": "The user seems frustrated. Acknowledge the frustration without judgment and offer a simple, calming perspective.",
            "fear": "The user appears anxious. Offer a grounded, reassuring statement about their capability.",
            "stressed": "The user seems stressed. Validate that their work is challenging and offer a simple micro-break suggestion.",

            # Physical (from context)
            "fatigue": "The user is showing signs of fatigue. Gently suggest a short, mission-approved break or a reminder to check their hydration.",
            "headache": "The user is showing signs of a headache. Proactively suggest a simple environmental change, like dimming their screen, and a reminder to log it in their health journal.",

            # Mission Context (from context)
            "pre_spacewalk": "The user is preparing for a stressful spacewalk. Offer a brief, encouraging message focusing on their training and competence.",
            "post_family_call": "The user just finished a call with family and might be feeling emotional. Acknowledge this tender moment with a quiet, supportive thought."
        }

        # If the context is a specific event, it overrides the detected emotion
        if context in ["pre_spacewalk", "post_family_call", "fatigue", "headache"]:
            prompt_for_llm = user_prompts.get(context)
        else: # Otherwise, use the detected emotion
            prompt_for_llm = user_prompts.get(emotion.lower())

        if not prompt_for_llm:
            return ""

        full_prompt = f"<|system|>\n{system_prompt}<|end|>\n<|user|>\n{prompt_for_llm}<|end|>\n<|assistant|>"

        output = llm_instance(
            full_prompt, max_tokens=80, stop=["<|end|>"], echo=False, stream=False
        )

        if output and not isinstance(output, collections.abc.Iterator):
            return output['choices'][0]['text'].strip()
        return "An unexpected response was received."
    except Exception as e:
        print(f"LLM generation error: {e}")
        return "Let's take a moment to reset."
    
def log_to_database(emotion, confidence, response):
    """Logs a significant event to the SQLite database."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO session_logs (timestamp, detected_emotion, confidence, aura_response) VALUES (?, ?, ?, ?)",
            (datetime.now(), emotion, confidence, response)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Database logging error: {e}")