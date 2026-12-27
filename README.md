# Self-hosted LLM platform (local CPU version)

One internal API over a self-hosted model: team keys, rate limits, monthly token quotas,
usage log, and a Grafana dashboard with latency, throughput and cost per team.

```mermaid
flowchart LR
  A[team apps] --> G[gateway] --> M[Ollama: qwen2.5 0.5B]
  G --> R[(Redis: limits, quotas, usage log)]
  P[Prometheus] --> G
  F[Grafana] --> P
```

**Not included (yet):** vLLM on GPUs, Kubernetes, autoscaling and Terraform. This is a single
machine, so it does not scale. The model is Apache-2.0 licensed; check the licence if you swap it.

## Run
```bash
docker compose up --build          # first run downloads several GB
python scripts/chat.py "What is Redis?"
```
- API: http://localhost:8080/docs
- Dashboard: http://localhost:3001 (Dashboards > LLM platform)

| team | demo key | requests/min | tokens/month |
|---|---|---|---|
| support | demo-support-key | 30 | 200000 |
| marketing | demo-marketing-key | 10 | 50000 |
| tiny (to see 429) | demo-tiny-key | 3 | 1000 |

The demo keys are public: replace them before anyone else can reach this.
`teams.json` stores SHA-256 hashes; restart the gateway after editing it.

## Cost per team
`server price per hour x team tokens / all tokens`, over the last hour. The price is
`SERVER_COST_PER_HOUR` (default 0.05 USD, a placeholder, not a real quote).

## Load test
Raise the support limits in `teams.json`, restart, then `python scripts/loadtest.py`.

| users | TTFT p95 (s) | latency p50 (s) | latency p95 (s) | tokens/s | errors |
|---|---|---|---|---|---|
| fill in with your own run, and state your CPU, RAM, model and date | | | | | |

## Decisions
- Own gateway instead of LiteLLM, to learn how limits and metering work.
- Ollama instead of vLLM so it runs on a laptop without a GPU. Both speak the OpenAI API.
- Quota is reserved before the call and corrected after, so parallel requests cannot overshoot
  by much. The reservation uses a character-based estimate, not a tokenizer.
- A gateway crash mid-request leaves that reservation charged.
- Rate limit uses fixed one-minute windows: simple, but allows a burst at the boundary.

## Tests
`pip install -r requirements-dev.txt && ruff check . && pytest -q` (needs Redis; wipes database 2).
They use a fake model server.
