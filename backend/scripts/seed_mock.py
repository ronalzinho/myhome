"""샘플 여행지 12곳을 Supabase tours 테이블에 넣는다. 다시 실행해도 된다.

실행: backend/.venv/Scripts/python.exe backend/scripts/seed_mock.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import config  # noqa: E402
from app.db import store  # noqa: E402
from app.errors import ApiError  # noqa: E402
from app.services import tour_data  # noqa: E402


def main():
    if not config.USE_SUPABASE:
        sys.exit("backend/.env 에 SUPABASE_URL 과 SUPABASE_SECRET_KEY 를 먼저 넣어 주세요.")
    tours, details = tour_data.from_files()
    empty = {"intro": {}, "info": [], "images": [], "pet": None, "barrier_free": None}
    rows = []
    for tour in tours:
        detail = details.get(tour["contentid"], {})
        extra = {col: detail.get(name, empty.get(col, "")) for col, name in tour_data.COLUMNS.items()}
        rows.append({**tour, **extra})
    try:
        store.upsert("tours", rows, "contentid")
    except ApiError:
        sys.exit("넣지 못했어요. 위 오류를 확인해 주세요. (schema.sql 을 실행했는지 확인)")
    print(f"{store.count('tours')}곳이 tours 테이블에 있어요.")


if __name__ == "__main__":
    main()
