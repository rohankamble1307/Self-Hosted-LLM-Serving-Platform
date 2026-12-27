"""OpenAI-compatible gateway in front of a self-hosted model."""
import hashlib
import json
import os
import time
from pathlib import Path

import httpx
from fastapi import FastAPI, Header, HTTPException, Response
from fastapi.responses import StreamingResponse
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel, ConfigDict, Field
from redis.asyncio import Redis

from .limits import admit, quota_key, settle

REQUESTS = Counter("gateway_requests", "Requests", ["team", "status"])
TOKENS = Counter("gateway_tokens", "Tokens", ["team", "kind"])
LATENCY = Histogram("gateway_latency_seconds", "Total latency",
                    buckets=(0.25, 0.5, 1, 2, 4, 8, 15, 30, 60, 120))
TTFT = Histogram("gateway_ttft_seconds", "Time to first token (streaming)",
                 buckets=(0.1, 0.25, 0.5, 1, 2, 4, 8, 15, 30, 60))
IN_FLIGHT = Gauge("gateway_in_flight", "Requests being served or waiting for the model")
HOURLY_COST = Gauge("gateway_server_cost_per_hour", "Configured server price per hour")


class Message(BaseModel):
    role: str = Field(pattern="^(system|user|assistant)$")
    content: str = Field(max_length=20_000)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    messages: list[Message] = Field(min_length=1, max_length=50)
    max_tokens: int = Field(default=200, ge=1, le=1024)
    temperature: float = Field(default=0.7, ge=0, le=2)
    stream: bool = False


def key_hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def create_app(redis: Redis, upstream: httpx.AsyncClient, teams: dict, model: str,
               hourly_cost: float = 0.0, clock=time.time) -> FastAPI:
    app = FastAPI(title="LLM gateway")
    by_key = {t["key_sha256"]: {"name": name, **t} for name, t in teams.items()}
    HOURLY_COST.set(hourly_cost)

    def authenticate(authorization: str) -> dict:
        key = authorization.removeprefix("Bearer ").strip()
        team = by_key.get(key_hash(key))
        if not team:
            raise HTTPException(401, "missing or unknown API key")
        return team

    async def finish(team: str, qkey: str, reserved: int, usage: dict | None,
                     status: int, started: float) -> None:
        prompt = int((usage or {}).get("prompt_tokens", 0))
        output = int((usage or {}).get("completion_tokens", 0))
        # No usage reported after a successful reply: keep the reservation (never undercharge).
        used = prompt + output if usage else (reserved if status in (200, 499) else 0)
        await settle(redis, qkey, reserved, used)
        TOKENS.labels(team, "input").inc(prompt)
        TOKENS.labels(team, "output").inc(output)
        REQUESTS.labels(team, str(status)).inc()
        LATENCY.observe(time.perf_counter() - started)
        IN_FLIGHT.dec()
        await redis.xadd("usage", {
            "team": team, "input": prompt, "output": output, "status": status,
            "ms": int((time.perf_counter() - started) * 1000),
        }, maxlen=100_000)

    @app.post("/v1/chat/completions")
    async def chat(body: ChatRequest, authorization: str = Header(default="")):
        team = authenticate(authorization)
        name = team["name"]
        # Rough upper estimate (about 1 token per 3 characters) plus the reply limit.
        reserve = sum(len(m.content) for m in body.messages) // 3 + body.max_tokens
        problem, qkey = await admit(redis, name, team["requests_per_minute"],
                                    team["monthly_tokens"], reserve, clock())
        if problem:
            REQUESTS.labels(name, "429").inc()
            raise HTTPException(429, problem)

        payload = body.model_dump() | {"model": model}
        if body.stream:
            payload["stream_options"] = {"include_usage": True}
        started = time.perf_counter()
        IN_FLIGHT.inc()
        response = None
        try:
            request = upstream.build_request("POST", "/v1/chat/completions", json=payload)
            response = await upstream.send(request, stream=body.stream)
            response.raise_for_status()
            if not body.stream:
                data = response.json()
                await finish(name, qkey, reserve, data.get("usage"), 200, started)
                return data
        except (httpx.HTTPError, ValueError) as error:
            if response is not None:
                await response.aclose()
            await finish(name, qkey, reserve, None, 502, started)
            raise HTTPException(502, "model server error") from error

        async def relay():
            usage, status, first = None, 499, True  # 499: client went away
            try:
                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    if first:
                        TTFT.observe(time.perf_counter() - started)
                        first = False
                    if line != "data: [DONE]":
                        usage = json.loads(line[6:]).get("usage") or usage
                    yield line + "\n\n"
                status = 200
            except (httpx.HTTPError, ValueError):
                status = 502
            finally:
                await response.aclose()
                await finish(name, qkey, reserve, usage, status, started)

        return StreamingResponse(relay(), media_type="text/event-stream")

    @app.get("/v1/usage")
    async def usage(authorization: str = Header(default="")):
        team = authenticate(authorization)
        used = int(await redis.get(quota_key(team["name"], clock())) or 0)
        return {"team": team["name"], "tokens_used_this_month": used,
                "monthly_tokens": team["monthly_tokens"]}

    @app.get("/health")
    async def health():
        await redis.ping()
        return {"ok": True}

    @app.get("/metrics")
    async def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return app


def app_factory() -> FastAPI:
    teams = json.loads(Path(os.getenv("TEAMS_FILE", "teams.json")).read_text())
    return create_app(
        Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379"), decode_responses=True),
        httpx.AsyncClient(base_url=os.getenv("MODEL_URL", "http://localhost:11434"), timeout=180),
        teams,
        os.getenv("MODEL_NAME", "qwen2.5:0.5b"),
        float(os.getenv("SERVER_COST_PER_HOUR", "0.05")),
    )
