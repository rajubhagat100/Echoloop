import os
import json
import httpx
from pydantic import BaseModel
from dotenv import dotenv_values

env = dotenv_values(".env")
api_key = env.get("OPENCODE_API_KEY")

print("OPENCODE_API_KEY loaded:", bool(api_key))

if not api_key:
    print("NO API KEY FOUND in .env")
    exit(1)

class SmokeTestResult(BaseModel):
    message: str
    success: bool

print("--- 1. Raw HTTP POST (Text Generation) ---")
url = "https://opencode.ai/zen/v1/responses"
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}
payload = {
    "model": "gpt-5.4-pro",
    "messages": [{"role": "user", "content": "Respond with a single word: hello."}]
}
try:
    resp = httpx.post(url, headers=headers, json=payload, timeout=15.0)
    print("Status:", resp.status_code)
    try:
        print("Raw JSON Response:", json.dumps(resp.json(), indent=2))
    except:
        print("Raw Text Response:", resp.text)
except Exception as e:
    print("HTTP Request Failed:", e)


print("\n--- 2. LangChain Structured Output Test ---")
try:
    from langchain_openai import ChatOpenAI
    
    llm = ChatOpenAI(
        model="gpt-5.4-pro",
        api_key=api_key,
        base_url="https://opencode.ai/zen/v1", 
        max_retries=0
    )
    
    structured_llm = llm.with_structured_output(SmokeTestResult)
    result = structured_llm.invoke("Respond with message 'hello' and success=true")
    print("LangChain Structured Output Result:", result)
except Exception as e:
    print("LangChain Structured Output Failed:")
    print(repr(e))
