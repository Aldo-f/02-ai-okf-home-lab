#!/usr/bin/env python3
"""FastAPI wrapper around the OKF RAG pipeline.

POST /search with {"question": "...", "k": 3} returns {answer, sources, confidence}.
Run: uvicorn rag_api:app --host 0.0.0.0 --port 8000
(or ./scripts/run_rag_api.sh from the bundle root)
"""
import sys
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Security
from fastapi.security.api_key import APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import hmac, time, threading
from collections import defaultdict, deque
from fastapi import Request
from fastapi.responses import JSONResponse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "rag"))

from rag_query import OKFRAGPipeline

# Per-client raw query: bypasses classification & LLM, returns snippet only.
_RAW_KWARGS = {"bypass_classifier": True, "use_llm": False}

app = FastAPI(title="OKF RAG API")

CORS_ALLOW_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "CORS_ALLOW_ORIGINS",
        "https://aldo-f.github.io,https://gh.usful.be,http://192.168.0.5:8001,http://localhost:8001",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOW_ORIGINS,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key"],
)


_hits = defaultdict(deque)
_hits_lock = threading.Lock()
RATE_LIMIT = int(os.environ.get("RAG_RATE_LIMIT_PER_MIN", "20"))
@app.middleware("http")
async def rate_limit(request: Request, call_next):
    if request.url.path.startswith("/search"):
        ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "?").split(",")[0].strip()
        now = time.monotonic()
        with _hits_lock:
            q = _hits[ip]
            while q and q[0] < now - 60:
                q.popleft()
            if len(q) >= RATE_LIMIT:
                return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})
            q.append(now)
    return await call_next(request)

pipeline = OKFRAGPipeline(bundle_path=os.environ.get("OKF_BUNDLE_PATH", str(Path(__file__).resolve().parent.parent)))


API_KEY_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)


async def get_api_key(api_key_header: str = Security(api_key_header)):
    if not api_key_header:
        raise HTTPException(status_code=403, detail="Could not validate credentials")
    expected_key = os.getenv("RAG_API_KEY")
    if not expected_key:
        raise HTTPException(status_code=500, detail="API key not configured on server")
    if not hmac.compare_digest(api_key_header, expected_key):
        raise HTTPException(status_code=403, detail="Could not validate credentials")
    return api_key_header


class QueryPayload(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    k: int = Field(default=3, ge=1, le=10)


@app.post("/search")
async def search(payload: QueryPayload, api_key: str = Security(get_api_key)):
    try:
        result = pipeline.query_with_answer(payload.question, k=payload.k)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    try:
        from chat_logger import log_chat
        log_chat(api_key, payload.question, result.get("answer",""), result.get("sources",[]), float(result.get("confidence", 0.0)), bool(result.get("llm_used", False)))
    except Exception:
        pass
    return result


class RawQueryPayload(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    k: int = Field(default=3, ge=1, le=10)


@app.post("/search/raw")
async def search_raw(payload: RawQueryPayload, api_key: str = Security(get_api_key)):
    """Raw query: bypasses greeting/off-topic gating and skips LLM.

    Returns the best snippet window + sources. Designed for Hermes/skills
    that want grounded answers without the classifier or LLM layer.
    """
    try:
        result = pipeline.query_with_answer(
            payload.question, k=payload.k, **_RAW_KWARGS
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return result


@app.get("/health")
async def health():
    return {"status": "ok"}

@app.get("/")
async def root():
    return {"message": "OKF RAG API is running", "docs": "/docs", "health": "/health"}
