import asyncio
import os

import httpx
from redis.asyncio import Redis

from gateway.app import create_app, key_hash
from tests.fake_llm import app as fake

REDIS = os.getenv("TEST_REDIS_URL", "redis://localhost:6379/2")  # this database is wiped


def run(test, rpm=100, quota=10_000):
    async def main():
        redis = Redis.from_url(REDIS, decode_responses=True)
        await redis.flushdb()
        teams = {"a": {"key_sha256": key_hash("ka"), "requests_per_minute": rpm,
                       "monthly_tokens": quota}}
        upstream = httpx.AsyncClient(transport=httpx.ASGITransport(fake), base_url="http://m")
        app = create_app(redis, upstream, teams, "m", clock=lambda: 1_800_000_000.0)
        client = httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="http://g",
                                   headers={"Authorization": "Bearer ka"})

        def ask(text="hi", **extra):
            body = {"messages": [{"role": "user", "content": text}], **extra}
            return client.post("/v1/chat/completions", json=body)

        async def used():
            return (await client.get("/v1/usage")).json()["tokens_used_this_month"]

        await test(client, ask, used, redis)
        await redis.aclose()

    asyncio.run(main())


def test_unknown_key_is_401():
    async def t(client, ask, used, redis):
        res = await client.get("/v1/usage", headers={"Authorization": "Bearer nope"})
        assert res.status_code == 401
    run(t)


def test_reply_is_metered_by_real_usage():
    async def t(client, ask, used, redis):
        assert (await ask()).status_code == 200
        assert await used() == 15
        assert (await redis.xlen("usage")) == 1
    run(t)


def test_streaming_is_metered_too():
    async def t(client, ask, used, redis):
        res = await ask(stream=True)
        assert "[DONE]" in res.text
        assert await used() == 15
    run(t)


def test_rate_limit_returns_429():
    async def t(client, ask, used, redis):
        codes = sorted(r.status_code for r in await asyncio.gather(*[ask() for _ in range(10)]))
        assert codes == [200] * 3 + [429] * 7
    run(t, rpm=3)


def test_parallel_requests_cannot_overshoot_quota():
    async def t(client, ask, used, redis):
        results = await asyncio.gather(*[ask(max_tokens=100) for _ in range(10)])
        assert any(r.status_code == 429 for r in results)
        assert await used() <= 250
    run(t, quota=250)


def test_failed_model_call_is_not_charged():
    async def t(client, ask, used, redis):
        assert (await ask("boom")).status_code == 502
        assert (await ask("boom", stream=True)).status_code == 502
        assert await used() == 0
    run(t)
