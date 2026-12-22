"""설정. backend/.env 를 읽고, 이미 있는 환경변수가 우선한다."""

import os
import secrets
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


def _read_env_file() -> dict[str, str]:
    if not ENV_FILE.exists():
        return {}
    pairs = {}
    for line in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            pairs[key.strip()] = value.strip().strip("\"'")
    return pairs


_file = _read_env_file()


def get(name: str, default: str = "") -> str:
    return os.environ.get(name, _file.get(name, default))


SUPABASE_URL = get("SUPABASE_URL").rstrip("/")
SUPABASE_SECRET_KEY = get("SUPABASE_SECRET_KEY")
USE_SUPABASE = bool(SUPABASE_URL and SUPABASE_SECRET_KEY)
ADMIN_KEY = get("ADMIN_KEY")
TOUR_API_KEY = get("TOUR_API_KEY")
# 다른 주소의 화면이 서버를 부를 수 있게 허용할 곳. 쉼표로 여러 개.
ALLOWED_ORIGINS = [
    o.strip().rstrip("/") for o in get("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()
]
HASH_SALT = get("HASH_SALT") or secrets.token_hex(16)
REVIEW_INTERVAL_SEC = int(get("REVIEW_INTERVAL_SEC", "30"))
COMMENT_INTERVAL_SEC = int(get("COMMENT_INTERVAL_SEC", "10"))
