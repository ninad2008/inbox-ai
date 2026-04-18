import requests
import json

# Test connection
try:
    resp = requests.get("http://localhost:11434/api/tags", timeout=5)
    print(f"Ollama status: {resp.status_code}")
    print(f"Models: {resp.json()}")
except Exception as e:
    print(f"Error: {e}")
