"""여행지 데이터. 지금은 backend/data 의 샘플 파일을 읽고, 나중에 Supabase 조회로 바꾼다."""

import json
import math
import re
from pathlib import Path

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

TOURS = [
    {**{key: clean(t.get(key)) for key in TOUR_FIELDS}, "firstimage": https(t.get("firstimage"))}
    for t in load("mockTours.json")["items"]
]
DETAILS = load("mockDetails.json")


def find(contentid: str) -> dict | None:
    return next((t for t in TOURS if t["contentid"] == contentid), None)


def search(region: str, type_: str, q: str, ids: set[str] | None) -> list[dict]:
    word = q.strip().lower()
    return [
        t
        for t in TOURS
        if (not region or t["areacode"] == region)
        and (not type_ or t["contenttypeid"] == type_)
        and (ids is None or t["contentid"] in ids)
        and (not word or word in f"{t['title']} {t['addr1']} {t['overview']}".lower())
    ]


def detail(contentid: str) -> dict:
    raw = dict(DETAILS.get(contentid, {}))
    images = raw.pop("images", [])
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
            {"imgname": clean(i.get("imgname")), "originimgurl": https(i.get("originimgurl"))} for i in images
        ],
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
        for t in TOURS
        if t["contentid"] != tour["contentid"] and t["mapx"] and t["mapy"]
    ]
    return sorted((t for t in found if t["dist"] <= radius_km), key=lambda t: t["dist"])


def festivals(areacode: str) -> list[dict]:
    found = []
    for t in TOURS:
        if t["contenttypeid"] == "15" and t["areacode"] == areacode:
            intro = DETAILS.get(t["contentid"], {}).get("intro", {})
            found.append({**t, **{k: clean(intro.get(k)) for k in ("eventstartdate", "eventenddate")}})
    return sorted(found, key=lambda t: t["eventstartdate"])


def related(tour: dict, count: int) -> list[dict]:
    """같은 지역을 먼저, 모자라면 같은 분류로 채운다."""
    others = [t for t in TOURS if t["contentid"] != tour["contentid"]]
    same_area = [t for t in others if t["areacode"] == tour["areacode"]]
    same_type = [
        t for t in others if t["areacode"] != tour["areacode"] and t["contenttypeid"] == tour["contenttypeid"]
    ]
    return (same_area + same_type)[:count]
