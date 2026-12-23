"""설정. 로컬은 backend/.env(환경변수 우선), Workers 는 Cloudflare 의 변수·비밀값을 읽는다.

Workers 는 배포할 때 코드를 미리 실행해 두므로, 값은 import 시점이 아니라 쓸 때 읽는다.
"""

import os
import re
import secrets
from pathlib import Path

from app.runtime import IS_WORKER

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


def _read_env_file() -> dict[str, str]:
    if IS_WORKER or not ENV_FILE.exists():
        return {}
    pairs = {}
    for line in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            pairs[key.strip()] = value.strip().strip("\"'")
    return pairs


_file = _read_env_file()
_local_salt = ""


def get(name: str, default: str = "") -> str:
    if IS_WORKER:
        from workers import env

        value = getattr(env, name, None)
        return value if isinstance(value, str) else default
    return os.environ.get(name, _file.get(name, default))


def __getattr__(name: str):
    """config.DATABASE_URL 처럼 쓰면 그때 읽는다."""
    global _local_salt
    if name == "DATABASE_URL":
        # Neon 화면에서 psql 명령째 복사해도 주소만 골라 쓴다.
        found = re.search(r"postgres(ql)?://[^\s'\"]+", get(name))
        return found.group(0) if found else ""
    if name in ("ADMIN_KEY", "TOUR_API_KEY"):
        return get(name)
    if name == "USE_DB":
        # Workers 에서는 메모리 저장소를 쓰지 않는다. 설정이 없으면 오류로 알린다.
        return IS_WORKER or bool(__getattr__("DATABASE_URL"))
    if name == "HASH_SALT":
        salt = get(name)
        if not salt and not IS_WORKER:
            _local_salt = _local_salt or secrets.token_hex(16)
        return salt or _local_salt
    if name == "REVIEW_INTERVAL_SEC":
        return int(get(name, "30"))
    if name == "COMMENT_INTERVAL_SEC":
        return int(get(name, "10"))
    if name == "ALLOWED_ORIGINS":
        value = get(name, "http://localhost:5173,http://127.0.0.1:5173")
        return [o.strip().rstrip("/") for o in value.split(",") if o.strip()]
    raise AttributeError(name)
