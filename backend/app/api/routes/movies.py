# 影片 API 路由

from fastapi import APIRouter

from app.models.tmdb import IdentifyRequest, IdentifyResponse, MovieCandidate
from app.services.movie_identity_service import movie_identity_service

router = APIRouter(prefix="/movies", tags=["movies"])


@router.post("/identify", response_model=IdentifyResponse)
async def identify_movie(request: IdentifyRequest) -> IdentifyResponse:
    """识别影片，返回候选列表"""
    candidates = await movie_identity_service.identify(
        title=request.title, year=request.year
    )

    # 选择推荐的 TMDB ID（置信度最高的）
    recommended_tmdb_id = candidates[0].tmdb_id if candidates else None

    return IdentifyResponse(
        candidates=candidates,
        recommended_tmdb_id=recommended_tmdb_id,
    )
