"""Streaming load test at several concurrency levels. Standard library only.
Raise the support team's limits in teams.json first, or you will mostly measure 429s."""
import json
import statistics
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = "http://localhost:8080/v1/chat/completions"
KEY = "demo-support-key"


def one(_):
    body = {"messages": [{"role": "user", "content": "Explain what an API is."}],
            "max_tokens": 60, "stream": True}
    request = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={
        "Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    start, first, tokens = time.perf_counter(), None, 0
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            done = False
            for line in response:
                if not line.startswith(b"data: "):
                    continue
                first = first or time.perf_counter() - start
                if line.strip() == b"data: [DONE]":
                    done = True
                    continue
                usage = json.loads(line[6:]).get("usage")
                tokens = usage["completion_tokens"] if usage else tokens
    except (urllib.error.URLError, OSError):
        return None
    return (first, time.perf_counter() - start, tokens) if done else None


def p95(values):
    return sorted(values)[max(0, round(0.95 * len(values) + 0.5) - 1)]


print("| users | TTFT p95 (s) | latency p50 (s) | latency p95 (s) | tokens/s | errors |")
print("|---|---|---|---|---|---|")
for users in (1, 4, 8):
    total = max(8, users * 3)
    began = time.perf_counter()
    with ThreadPoolExecutor(users) as pool:
        results = list(pool.map(one, range(total)))
    wall = time.perf_counter() - began
    ok = [r for r in results if r]
    errors = f"{100 * (total - len(ok)) / total:.0f}%"
    if not ok:
        print(f"| {users} | - | - | - | - | {errors} |")
        continue
    print(f"| {users} | {p95([r[0] for r in ok]):.2f} | {statistics.median(r[1] for r in ok):.2f} "
          f"| {p95([r[1] for r in ok]):.2f} | {sum(r[2] for r in ok) / wall:.1f} | {errors} |")
