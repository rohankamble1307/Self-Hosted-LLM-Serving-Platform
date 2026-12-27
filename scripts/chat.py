"""Ask the model something. Usage: python scripts/chat.py "question" [api-key]"""
import json
import sys
import urllib.error
import urllib.request

question = sys.argv[1] if len(sys.argv) > 1 else "Say hello in one sentence."
key = sys.argv[2] if len(sys.argv) > 2 else "demo-support-key"
request = urllib.request.Request(
    "http://localhost:8080/v1/chat/completions",
    data=json.dumps({"messages": [{"role": "user", "content": question}]}).encode(),
    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
)
try:
    with urllib.request.urlopen(request, timeout=180) as response:
        print(json.load(response)["choices"][0]["message"]["content"])
except urllib.error.HTTPError as error:
    print(error.code, error.read().decode())
