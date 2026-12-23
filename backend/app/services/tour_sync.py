"""TourAPI 응답을 tours 테이블 행으로 바꿔 저장한다."""

import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from app import config, runtime
from app.db import now_iso, store
from app.errors import ApiError
from app.services import tour_api

# TourAPI lDongRegnCd -> 화면의 areacode
AREAS = {"11": "1", "41": "31", "51": "32", "47": "35", "52": "37", "26": "6", "50": "39"}
TYPES = ("12", "14", "15", "39")
TEXT_COLUMNS = {
    "title": "title", "addr1": "addr1", "addr2": "addr2", "zipcode": "zipcode", "tel": "tel",
    "mapx": "mapx", "mapy": "mapy", "cpyrht_div_cd": "cpyrhtDivCd", "ldong_regn_cd": "lDongRegnCd",
    "ldong_signgu_cd": "lDongSignguCd", "lcls_systm1": "lclsSystm1", "lcls_systm2": "lclsSystm2",
    "lcls_systm3": "lclsSystm3", "createdtime": "createdtime", "modifiedtime": "modifiedtime",
}
BLANK_DETAIL = {"overview": "", "homepage": "", "intro": {}, "info": [], "images": [], "pet": None, "barrier_free": None}
FRESH = timedelta(days=7)
RETRY_SEC = 600

_tried: dict[str, float] = {}
_barrier_free_allowed = True


def secure(url) -> str:
    return (url or "").replace("http://", "https://", 1)


def to_row(item: dict) -> dict | None:
    """목록 응답 한 건. 우리가 다루지 않는 지역·분류는 None."""
    area = AREAS.get(str(item.get("lDongRegnCd", "")))
    kind = str(item.get("contenttypeid", ""))
    if not area or kind not in TYPES or not item.get("title"):
        return None
    return {
        "contentid": str(item["contentid"]), "contenttypeid": kind, "areacode": area,
        **{column: str(item.get(name) or "") for column, name in TEXT_COLUMNS.items()},
        "firstimage": secure(item.get("firstimage")), "firstimage2": secure(item.get("firstimage2")),
        "updated_at": now_iso(),
    }


def save_list(rows: list[dict], festival_dates: dict[str, dict]) -> int:
    """목록을 저장한다. 이미 가져온 상세 정보는 지우지 않는다."""
    existing = {r["contentid"]: r for r in select_all()}
    new, known = [], []
    for row in rows:
        old = existing.get(row["contentid"])
        if old and old.get("detail_synced_at"):
            # 원본이 바뀌었으면 다음에 볼 때 상세를 다시 가져온다.
            same = old["modifiedtime"] == row["modifiedtime"]
            known.append({**row, "detail_synced_at": old["detail_synced_at"] if same else None})
        else:
            new.append({**row, **BLANK_DETAIL, "intro": festival_dates.get(row["contentid"], {})})
    for batch in (new, known):
        for start in range(0, len(batch), 200):
            store.upsert("tours", batch[start : start + 200], "contentid")
    return len(new)


def replace_sample(contentid: str) -> bool:
    """샘플 여행지의 번호는 원본에서 다른 곳일 수 있어, 지역·분류까지 원본으로 덮어쓴다."""
    try:
        items = tour_api.call("detailCommon2", contentId=contentid)
    except tour_api.TourApiError as error:
        print(f"TourAPI {error}")
        return False
    row = to_row(items[0]) if items else None
    if not row:
        return False
    store.upsert("tours", [{**row, **BLANK_DETAIL, "detail_synced_at": None}], "contentid")
    return True


def select_all(where: dict | None = None, columns: str = "*") -> list[dict]:
    """Supabase 는 한 번에 1000행까지만 주므로 나눠 읽는다."""
    rows: list[dict] = []
    while True:
        page = store.select("tours", where, [("contentid", False)], 1000, len(rows), columns)
        rows += page
        if len(page) < 1000:
            return rows


def needs_detail(row: dict) -> bool:
    synced = row.get("detail_synced_at")
    return not synced or datetime.now(timezone.utc) - datetime.fromisoformat(synced) > FRESH


def fetch_detail(contentid: str, kind: str) -> tuple[dict, bool]:
    """(바꿀 컬럼, 전부 성공했는지). 실패한 호출의 컬럼은 건드리지 않는다."""
    global _barrier_free_allowed
    calls = {
        "common": ("detailCommon2", {}),
        "intro": ("detailIntro2", {"contentTypeId": kind}),
        "info": ("detailInfo2", {"contentTypeId": kind}),
        "images": ("detailImage2", {"imageYN": "Y", "numOfRows": 20}),
        "pet": ("detailPetTour2", {}),
    }
    if _barrier_free_allowed:
        calls["barrier_free"] = ("detailWithTour2", {"service": "KorWithService2"})

    def run(entry):
        operation, params = entry
        try:
            return tour_api.call(operation, contentId=contentid, **params)
        except tour_api.TourApiError as error:
            print(f"TourAPI {error}")
            return error

    if runtime.IS_WORKER:
        results = {name: run(entry) for name, entry in calls.items()}
    else:
        with ThreadPoolExecutor(len(calls)) as pool:
            results = dict(zip(calls, pool.map(run, calls.values())))

    barrier = results.get("barrier_free")
    if isinstance(barrier, tour_api.TourApiError) and barrier.status == 403:
        # 무장애 여행정보는 따로 활용신청해야 한다. 신청 전에는 다시 부르지 않는다.
        _barrier_free_allowed = False
        del results["barrier_free"]

    ok = {name: items for name, items in results.items() if not isinstance(items, Exception)}
    values: dict = {}
    if ok.get("common"):
        common = ok["common"][0]
        values.update({c: str(common[n]) for c, n in TEXT_COLUMNS.items() if common.get(n)})
        values.update(overview=common.get("overview", ""), homepage=common.get("homepage", ""),
                      firstimage=secure(common.get("firstimage")), firstimage2=secure(common.get("firstimage2")))
    if "intro" in ok:
        values["intro"] = ok["intro"][0] if ok["intro"] else {}
    if "info" in ok:
        # 음식점 반복 정보는 이름이 달라 화면에 쓸 수 있는 것만 남긴다.
        values["info"] = [i for i in ok["info"] if i.get("infoname")]
    if "images" in ok:
        values["images"] = [{k: i.get(k, "") for k in ("originimgurl", "smallimageurl", "imgname", "cpyrhtDivCd")}
                            for i in ok["images"]]
    for name in ("pet", "barrier_free"):
        if name in ok:
            values[name] = ok[name][0] if ok[name] else None
    complete = len(ok) == len(results) and bool(ok.get("common"))
    return values, complete


def refresh_detail(contentid: str) -> bool:
    """상세를 처음 보거나 7일이 지났으면 가져와 저장한다. 저장했으면 True."""
    if not (config.USE_SUPABASE and config.TOUR_API_KEY):
        return False
    rows = store.select("tours", {"contentid": contentid}, limit=1)
    if not rows or not needs_detail(rows[0]) or time.monotonic() - _tried.get(contentid, -RETRY_SEC) < RETRY_SEC:
        return False
    _tried[contentid] = time.monotonic()
    values, complete = fetch_detail(contentid, rows[0]["contenttypeid"])
    # 원본에 없는 번호(샘플 여행지)는 그대로 둔다.
    if "title" not in values:
        return False
    if complete:
        values["detail_synced_at"] = values["overview_synced_at"] = now_iso()
    try:
        store.update("tours", {"contentid": contentid}, values)
    except ApiError:
        return False
    return True
