"""Pydantic 模型"""

from pydantic import BaseModel


class HotTrend(BaseModel):
    keyword: str
    count: int


class SourceSummary(BaseModel):
    sources: dict[str, int]


class HealthResponse(BaseModel):
    status: str
    redis_connected: bool


class DigestItem(BaseModel):
    rank: int
    keyword: str
    count: int
