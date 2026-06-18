# TMDB 数据模型

from pydantic import BaseModel


class MovieCandidate(BaseModel):
    """影片识别候选结果"""

    tmdb_id: int
    title: str
    original_title: str | None = None
    localized_title: str | None = None
    year: int | None = None
    poster_url: str | None = None
    confidence: int  # 0-100 置信度
    reason: str  # 匹配理由


class IdentifyResponse(BaseModel):
    """影片识别响应"""

    candidates: list[MovieCandidate]
    recommended_tmdb_id: int | None = None


class IdentifyRequest(BaseModel):
    """影片识别请求"""

    title: str
    year: int | None = None
