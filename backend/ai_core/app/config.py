import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Base directory navigation to find backend/.env
# This file is at backend/ai_core/app/config.py
# so parent is app, parent.parent is ai_core, parent.parent.parent is backend
APP_DIR = Path(__file__).resolve().parent
AI_CORE_DIR = APP_DIR.parent
BACKEND_DIR = AI_CORE_DIR.parent

env_path = BACKEND_DIR / ".env"
load_dotenv(dotenv_path=env_path)
class Config:
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock")
    GENERATOR_MODEL = os.getenv("GENERATOR_MODEL", "mock-model")
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")

config = Config()
