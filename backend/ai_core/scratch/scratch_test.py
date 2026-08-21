import os
import json
import httpx
from pydantic import BaseModel
from dotenv import dotenv_values

env = dotenv_values(".env")
api_key = env.get("OPENCODE_API_KEY") or env.get("OPENAI_API_KEY") or "mock-opencode-key"

if not api_key:
    print("NO API KEY FOUND")
    exit(1)

class SmokeTestResult(BaseModel):
    message: str
    success: bool

print("--- 1. Raw HTTP POST ---")
url = "https://opencode.ai/zen/v1/responses"
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}
payload = {
    "model": "gpt-5.4-pro",
    "messages": [{"role": "user", "content": "Say hello world."}]
}
try:
    resp = httpx.post(url, headers=headers, json=payload, timeout=10.0)
    print("Status:", resp.status_code)
    try:
        print("Raw JSON Response:", json.dumps(resp.json(), indent=2))
    except:
        print("Raw Text Response:", resp.text)
except Exception as e:
    print("HTTP Request Failed:", e)


print("\n--- 2. LangChain ChatOpenAI Test ---")
try:
    from langchain_openai import ChatOpenAI
    # Trying base_url as the full URL minus /chat/completions to see if it works
    # But if the endpoint is exactly /responses, LangChain might append /chat/completions.
    # Let's try base_url="https://opencode.ai/zen/v1" first if standard, 
    # but the prompt says the endpoint is /responses.
    
    # We will test LangChain's native structured output
    llm = ChatOpenAI(
        model="gpt-5.4-pro",
        api_key=api_key,
        base_url="https://opencode.ai/zen/v1", # typical OpenAI wrapper
        max_retries=0
    )
    
    structured_llm = llm.with_structured_output(SmokeTestResult)
    result = structured_llm.invoke("Respond with a message 'hello' and success=true")
    print("LangChain Structured Output Result:", result)
except Exception as e:
    print("LangChain test failed:", repr(e))
