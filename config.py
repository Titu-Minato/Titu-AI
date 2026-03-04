"""
Titu AI — Centralized Configuration
"""
import os
from dotenv import load_dotenv

# Load .env file
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Paths
INTENTS_FILE = os.path.join(BASE_DIR, "data", "intents.json")
MODEL_FILE = os.path.join(BASE_DIR, "models", "Traindata.pth")

# Training
NUM_EPOCHS = 1000
BATCH_SIZE = 8
LEARNING_RATE = 0.001
HIDDEN_SIZE = 8

# ML Intent
CONFIDENCE_THRESHOLD = 0.85

# TTS
TTS_RATE = 170
TTS_VOICE_INDEX = 0

# Flask
FLASK_HOST = "0.0.0.0"
FLASK_PORT = 5000
FLASK_DEBUG = False

# Bot
BOT_NAME = "Titu"

# Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
