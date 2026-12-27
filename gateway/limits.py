"""Per-team rate limit and monthly token quota, kept in Redis."""
import time

# Check and reserve in one atomic step, so parallel requests cannot all slip under the limit.
ADMIT = """
local used = tonumber(redis.call('GET', KEYS[2]) or '0')
if used + tonumber(ARGV[2]) > tonumber(ARGV[3]) then return 2 end
local n = redis.call('INCR', KEYS[1])
if n == 1 then redis.call('EXPIRE', KEYS[1], 120) end
if n > tonumber(ARGV[1]) then return 1 end
redis.call('INCRBY', KEYS[2], ARGV[2])
redis.call('EXPIRE', KEYS[2], 3456000)
return 0
"""


def quota_key(team: str, now: float) -> str:
    return f"quota:{team}:{time.strftime('%Y-%m', time.gmtime(now))}"


async def admit(redis, team: str, rpm: int, quota: int, reserve: int, now: float):
    """Returns (problem or None, quota key to settle later)."""
    qkey = quota_key(team, now)
    code = await redis.eval(ADMIT, 2, f"rate:{team}:{int(now // 60)}", qkey, rpm, reserve, quota)
    problems = {1: "rate limit reached, retry next minute", 2: "monthly token quota exhausted"}
    return problems.get(int(code)), qkey


async def settle(redis, qkey: str, reserved: int, used: int) -> None:
    await redis.incrby(qkey, used - reserved)
