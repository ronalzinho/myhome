from fastapi import APIRouter, Query

from app.errors import ApiError
from app.services import tour_data

router = APIRouter(prefix="/api/tours", tags=["여행지"])


def must_find(contentid: str) -> dict:
    tour = tour_data.find(contentid)
    if tour is None:
        raise ApiError(404, "TOUR_NOT_FOUND", "여행지를 찾을 수 없어요.")
    return tour


@router.get("")
def list_tours(
    region: str = "",
    type: str = "",
    q: str = "",
    ids: str | None = None,
    page: int = Query(1, ge=1),
    size: int = Query(24, ge=1, le=2000),
):
    wanted = None if ids is None else set(ids.split(","))
    items = tour_data.search(region, type, q, wanted)
    start = (page - 1) * size
    return {"items": items[start : start + size], "total": len(items)}


@router.get("/{contentid}")
def get_tour(contentid: str):
    must_find(contentid)
    tour_data.refresh(contentid)
    tour = must_find(contentid)
    return {
        **tour,
        **tour_data.detail(contentid),
        "nearby": tour_data.nearby(tour),
        "festivals": tour_data.festivals(tour["areacode"]),
    }


@router.get("/{contentid}/related")
def get_related(contentid: str, count: int = Query(3, ge=1, le=10)):
    return {"items": tour_data.related(must_find(contentid), count)}
