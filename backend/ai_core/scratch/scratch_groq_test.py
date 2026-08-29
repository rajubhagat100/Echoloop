import os
import json
from pydantic import BaseModel
from dotenv import dotenv_values

env = dotenv_values(".env")
api_key = env.get("GROQ_API_KEY")

print("GROQ_API_KEY loaded:", bool(api_key))

if not api_key:
    exit(1)

class SmokeTestResult(BaseModel):
    message: str
    success: bool

from langchain_openai import ChatOpenAI
from ai_core.app.llm.groq import GroqProvider

provider = GroqProvider("openai/gpt-oss-120b", api_key)

print("\n--- 1. Authentication & Text Generation ---")
try:
    text_result = provider.generate_text("Say 'hello groq'")
    print("Success. Response:", text_result.value)
except Exception as e:
    print("Failed:", repr(e))

print("\n--- 2. Structured JSON & Pydantic Validation ---")
try:
    struct_result = provider.generate_structured("Respond with message 'hello' and success=true", SmokeTestResult)
    print("Success. Response:", struct_result.value)
    print("Type:", type(struct_result.value))
except Exception as e:
    print("Failed:", repr(e))
