"""여행지 데이터. Supabase 설정이 있으면 tours 테이블을, 없으면 backend/data 의 샘플 파일을 읽는다."""

import json
import math
import re
import time
from datetime import date
from pathlib import Path

from app import config
from app.db import store
from app.services import tour_sync

DATA = Path(__file__).resolve().parents[2] / "data"


def clean(value) -> str:
    """태그와 여러 칸 공백을 정리한다. 문자열이 아니면 빈 글자."""
    if not isinstance(value, str):
        return ""
    text = re.sub(r"<br\s*/?>", " ", value, flags=re.I)
    text = re.sub(r"<[^>]*>", "", text).replace("&nbsp;", " ").replace("&amp;", "&")
    return " ".join(text.split())


def https(value) -> str:
    return re.sub(r"^http://", "https://", value.strip(), flags=re.I) if isinstance(value, str) else ""


def clean_all(obj: dict | None) -> dict | None:
    return None if obj is None else {key: clean(value) for key, value in obj.items()}


def load(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


TOUR_FIELDS = ("contentid", "contenttypeid", "areacode", "title", "addr1", "tel", "mapx", "mapy", "overview")
MAX_PHOTOS = 20

# DB 컬럼 이름 -> 응답 필드 이름
COLUMNS = {
    "addr2": "addr2", "zipcode": "zipcode", "firstimage2": "firstimage2", "cpyrht_div_cd": "cpyrhtDivCd",
    "homepage": "homepage", "ldong_regn_cd": "lDongRegnCd", "ldong_signgu_cd": "lDongSignguCd",
    "lcls_systm1": "lclsSystm1", "lcls_systm2": "lclsSystm2", "lcls_systm3": "lclsSystm3",
    "createdtime": "createdtime", "modifiedtime": "modifiedtime", "intro": "intro", "info": "info",
    "images": "images", "pet": "pet", "barrier_free": "barrierFree",
}


def basic(t: dict) -> dict:
    return {
        **{key: clean(t.get(key)) for key in TOUR_FIELDS},
        "firstimage": https(t.get("firstimage")),
        # 저작권 유형 Type3 사진은 자르면 안 되므로 화면이 알아야 한다.
        "cpyrhtDivCd": t.get("cpyrht_div_cd") or t.get("cpyrhtDivCd") or "",
    }


def from_files() -> tuple[list[dict], dict]:
    return [basic(t) for t in load("mockTours.json")["items"]], load("mockDetails.json")


LIST_COLUMNS = ",".join((*TOUR_FIELDS, "firstimage", "cpyrht_div_cd"))
TTL_SEC = 60

_cache: tuple[float, list[dict]] | None = None


def all_tours() -> list[dict]:
    """여행지 목록(기본 필드). Supabase 는 60초 동안 다시 쓰지 않고 읽는다."""
    global _cache
    if _cache is None or (config.USE_SUPABASE and time.monotonic() - _cache[0] > TTL_SEC):
        if config.USE_SUPABASE:
            rows = tour_sync.select_all(columns=LIST_COLUMNS)
            tours = sorted((basic(r) for r in rows), key=lambda t: (not t["firstimage"], t["title"]))
        else:
            tours = from_files()[0]
        _cache = (time.monotonic(), tours)
    return _cache[1]


def raw_detail(contentid: str) -> dict:
    if not config.USE_SUPABASE:
        return from_files()[1].get(contentid, {})
    rows = store.select("tours", {"contentid": contentid}, limit=1)
    if not rows:
        return {}
    row = rows[0]
    found = {name: row[col] for col, name in COLUMNS.items() if row[col] is not None}
    found["source"] = "tourapi" if row.get("detail_synced_at") else "pending"
    return found


def festival_intros() -> dict[str, dict]:
    if not config.USE_SUPABASE:
        return {key: value.get("intro", {}) for key, value in from_files()[1].items()}
    rows = tour_sync.select_all({"contenttypeid": "15"}, "contentid,intro")
    return {r["contentid"]: r["intro"] for r in rows}


def refresh(contentid: str):
    """상세를 볼 때 TourAPI 에서 새로 가져왔으면 저장해 둔 목록을 버린다."""
    global _cache
    if tour_sync.refresh_detail(contentid):
        _cache = None


def find(contentid: str) -> dict | None:
    return next((t for t in all_tours() if t["contentid"] == contentid), None)


def search(region: str, type_: str, q: str, ids: set[str] | None) -> list[dict]:
    word = q.strip().lower()
    return [
        t
        for t in all_tours()
        if (not region or t["areacode"] == region)
        and (not type_ or t["contenttypeid"] == type_)
        and (ids is None or t["contentid"] in ids)
        and (not word or word in f"{t['title']} {t['addr1']} {t['overview']}".lower())
    ]


def detail(contentid: str) -> dict:
    raw = dict(raw_detail(contentid))
    images = raw.pop("images", [])
    source = raw.pop("source", "sample")
    intro = raw.pop("intro", {})
    info = raw.pop("info", [])
    pet = raw.pop("pet", None)
    barrier_free = raw.pop("barrierFree", None)
    # 홈페이지는 '<a href="...">' 같은 HTML로 올 수 있어서 http(s) 주소만 꺼낸다.
    homepage = re.search(r"https?://[^\s\"'<>]+", raw.pop("homepage", "") or "")
    return {
        **clean_all(raw),
        "homepage": homepage.group() if homepage else "",
        "images": [
            {"imgname": clean(i.get("imgname")), "originimgurl": https(i.get("originimgurl"))}
            for i in images[:MAX_PHOTOS]
        ],
        "source": source,
        "intro": clean_all(intro),
        "info": [clean_all(i) for i in info],
        "pet": clean_all(pet),
        "barrierFree": clean_all(barrier_free),
    }


def distance_km(a: dict, b: dict) -> float:
    lat1, lon1, lat2, lon2 = (math.radians(float(v)) for v in (a["mapy"], a["mapx"], b["mapy"], b["mapx"]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def nearby(tour: dict, radius_km: float = 20) -> list[dict]:
    if not (tour["mapx"] and tour["mapy"]):
        return []
    found = [
        {**t, "dist": round(distance_km(tour, t), 1)}
        for t in all_tours()
        if t["contentid"] != tour["contentid"] and t["mapx"] and t["mapy"]
    ]
    return sorted((t for t in found if t["dist"] <= radius_km), key=lambda t: t["dist"])[:10]


def festivals(areacode: str) -> list[dict]:
    found = []
    intros = festival_intros()
    for t in all_tours():
        if t["contenttypeid"] == "15" and t["areacode"] == areacode:
            intro = intros.get(t["contentid"]) or {}
            found.append({**t, **{k: clean(intro.get(k)) for k in ("eventstartdate", "eventenddate")}})
    today = date.today().strftime("%Y%m%d")
    upcoming = [t for t in found if t["eventenddate"] >= today]
    return sorted(upcoming, key=lambda t: t["eventstartdate"])


def related(tour: dict, count: int) -> list[dict]:
    """같은 지역을 먼저, 모자라면 같은 분류로 채운다."""
    others = [t for t in all_tours() if t["contentid"] != tour["contentid"]]
    same_area = [t for t in others if t["areacode"] == tour["areacode"]]
    same_type = [
        t for t in others if t["areacode"] != tour["areacode"] and t["contenttypeid"] == tour["contenttypeid"]
    ]
    return (same_area + same_type)[:count]
