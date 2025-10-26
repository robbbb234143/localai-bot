import os
import requests

# Load values from environment
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
OPENAI_BASE_URL = os.environ.get("OPENAI_BASE_URL")

print("OpenAI Key:", OPENAI_API_KEY)
print("Base URL:", OPENAI_BASE_URL)

if not OPENAI_API_KEY or not OPENAI_BASE_URL:
    print("Error: OPENAI_API_KEY or OPENAI_BASE_URL not set in environment.")
    exit(1)

# Test the key by sending a simple request
headers = {
    "Authorization": f"Bearer {OPENAI_API_KEY}",
    "Content-Type": "application/json"
}

data = {
    "model": "gpt-4o-mini",
    "messages": [
        {"role": "user", "content": "Hello! Can you respond to me?"}
    ]
}

try:
    response = requests.post(f"{OPENAI_BASE_URL}/chat/completions", headers=headers, json=data)
    print("Status code:", response.status_code)
    print("Response:", response.json())
except Exception as e:
    print("Error connecting to OpenRouter:", e)

