import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = APP_DIR.parent
env_path = BACKEND_DIR / ".env"
load_dotenv(dotenv_path=env_path)

class Config:
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock")
    GENERATOR_MODEL = os.getenv("GENERATOR_MODEL", "mock-model")
    EVALUATION_MODEL = os.getenv("EVALUATION_MODEL", "openai/gpt-oss-120b")
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    GROQ_API_KEY = os.getenv("GROQ_API_KEY")
    TARGET_AGENT_URL = os.getenv("TARGET_AGENT_URL")

config = Config()
