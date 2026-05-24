"""FastAPI 主入口 — 热点查询 API + 邮件调度"""

import os
import json
from datetime import datetime
from contextlib import asynccontextmanager
from fastapi import FastAPI, Query
from prometheus_client import generate_latest, REGISTRY
from fastapi.responses import Response

from api.models import HotTrend, SourceSummary, HealthResponse
from digest.mailer import build_digest_html, send_digest
from digest.searcher import search_trends
# from digest.scheduler import start_scheduler

REDIS_HOST = os.environ.get("REDIS_HOST", "redis")
REDIS_PORT = int(os.environ.get("REDIS_PORT", "6379"))

_redis = None


def get_redis():
    global _redis
    if _redis is None:
        import redis as r
        _redis = r.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
    return _redis


@asynccontextmanager
async def lifespan(app: FastAPI):
    import redis as r
    global _redis
    try:
        _redis = r.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
        _redis.ping()
        print(f"Redis connected: {REDIS_HOST}:{REDIS_PORT}")
    except Exception as e:
        print(f"Redis connection failed: {e}")
        _redis = None
    # scheduler = start_scheduler()
    yield
    # scheduler.shutdown()
    if _redis:
        _redis.close()


app = FastAPI(title="Realtime Trends", version="0.1.0", lifespan=lifespan)


@app.get("/health", response_model=HealthResponse)
async def health():
    redis_ok = False
    if _redis:
        try:
            redis_ok = _redis.ping()
        except Exception:
            redis_ok = False
    return {"status": "ok", "redis_connected": redis_ok}


@app.get("/api/v1/hot-trends")
async def hot_trends(window: str = Query("10min", regex="^(10min|1h|24h)$"), top_n: int = Query(10, ge=1, le=50)):
    """获取实时热点关键词 TopN"""
    key = {"10min": "hot_10min", "1h": "hot_1h", "24h": "hot_24h"}.get(window, "hot_10min")
    r = get_redis()
    if not r:
        return {"window": window, "trends": []}
    try:
        data = r.zrevrange(key, 0, top_n - 1, withscores=True)
        trends = [HotTrend(keyword=k, count=int(c)).model_dump() for k, c in data]
    except Exception:
        trends = []
    return {"window": window, "trends": trends}


@app.get("/api/v1/source-summary")
async def source_summary():
    """各源数据量统计"""
    r = get_redis()
    if not r:
        return {"sources": {}}
    try:
        data = r.hgetall("source_counts")
        sources = {k: int(v) for k, v in data.items()}
    except Exception:
        sources = {}
    return {"sources": sources}


@app.get("/metrics")
async def metrics():
    return Response(content=generate_latest(REGISTRY), media_type="text/plain")


@app.get("/api/v1/digest")
async def trigger_digest():
    """手动触发邮件摘要（基于热点关键词 + Qdrant 文章检索）"""
    r = get_redis()
    if not r:
        return {"sent": False, "error": "Redis not connected"}
    try:
        # 1. 从 Redis 取热点关键词
        trends = r.zrevrange("hot_1h", 0, 9, withscores=True)
        keywords = [k for k, _ in trends]
        if not keywords:
            # fallback: 拿不到热词就发空邮件
            html_body = build_digest_html([])
            sent = send_digest(html_body)
            return {"sent": sent, "articles": 0}

        # 2. 搜 Qdrant
        articles = search_trends(keywords)

        # 3. 发邮件
        html_body = build_digest_html(articles)
        sent = send_digest(html_body)
        return {"sent": sent, "articles": len(articles), "keywords": keywords[:5]}
    except Exception as e:
        return {"sent": False, "error": str(e)}
