"""Stand-in model server for tests and for trying the gateway without a model."""
import json

from fastapi import FastAPI
from fastapi.responses import JSONResponse, StreamingResponse

app = FastAPI()
USAGE = {"prompt_tokens": 10, "completion_tokens": 5}


@app.post("/v1/chat/completions")
async def chat(body: dict):
    if body["messages"][0]["content"] == "boom":
        return JSONResponse({"error": "boom"}, status_code=500)
    if not body.get("stream"):
        return {"choices": [{"message": {"content": "hello"}}], "usage": USAGE}

    async def chunks():
        yield f'data: {json.dumps({"choices": [{"delta": {"content": "hello"}}]})}\n\n'
        yield f'data: {json.dumps({"choices": [], "usage": USAGE})}\n\n'
        yield "data: [DONE]\n\n"

    return StreamingResponse(chunks(), media_type="text/event-stream")
