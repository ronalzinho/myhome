"""TourAPI 에서 여행지 목록을 가져와 Supabase tours 테이블에 저장한다. 다시 실행해도 된다.

실행: backend/.venv/Scripts/python.exe backend/scripts/sync_tours.py
--rows N : 지역·분류마다 가져올 개수 (기본 20). API 는 28번 호출한다.
"""

import argparse
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import config  # noqa: E402
from app.errors import ApiError  # noqa: E402
from app.services import tour_api, tour_data, tour_sync  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=20, choices=range(1, 101), metavar="1~100")
    rows_per = parser.parse_args().rows
    if not (config.USE_SUPABASE and config.TOUR_API_KEY):
        sys.exit("backend/.env 에 SUPABASE_URL, SUPABASE_SECRET_KEY, TOUR_API_KEY 가 필요해요.")

    found, dates, failed = {}, {}, 0
    today = date.today().strftime("%Y%m%d")
    for region in tour_sync.AREAS:
        for kind in tour_sync.TYPES:
            try:
                if kind == "15":
                    # 축제는 지금 하거나 예정된 것만 가져온다.
                    items = tour_api.call("searchFestival2", eventStartDate=today, lDongRegnCd=region,
                                          numOfRows=rows_per, arrange="Q")
                else:
                    items = tour_api.call("areaBasedList2", lDongRegnCd=region, contentTypeId=kind,
                                          numOfRows=rows_per, arrange="Q")
            except tour_api.TourApiError as error:
                print(f"실패 (지역 {region}, 분류 {kind}) {error}")
                failed += 1
                continue
            for item in items:
                row = tour_sync.to_row(item)
                if row:
                    found[row["contentid"]] = row
                    if kind == "15":
                        dates[row["contentid"]] = {k: item.get(k, "") for k in ("eventstartdate", "eventenddate")}
    if not found:
        sys.exit("가져온 것이 없어요.")
    try:
        added = tour_sync.save_list(list(found.values()), dates)
        # 예전 샘플 여행지 중 원본에 있는 번호는 실제 정보로 바꾼다. (상세는 화면에서 볼 때 가져온다)
        samples = [t["contentid"] for t in tour_data.from_files()[0] if t["contentid"] not in found]
        kept = [i for i in samples if not tour_sync.replace_sample(i)]
        total = len(tour_sync.select_all())
    except ApiError:
        sys.exit("저장하지 못했어요. 위 오류를 확인해 주세요.")
    print(f"가져온 곳 {len(found)} (새로 저장·갱신 {added}), 실패한 호출 {failed}, 전체 {total}곳")
    if kept:
        print("실제 정보로 바꾸지 못한 샘플 번호:", ", ".join(kept))


if __name__ == "__main__":
    main()
