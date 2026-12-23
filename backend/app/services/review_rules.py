"""후기 규칙: 빈 후기 거절, 200자 초과 거절, 저장은 백엔드에서만. 그리고 도배 방지."""

from datetime import datetime, timedelta, timezone

from app.db import store
from app.errors import ApiError
from app.services import security

MAX_CONTENT = 200


def content(value: str) -> str:
    text = value.strip()
    if not text:
        raise ApiError(400, "EMPTY_CONTENT", "내용을 입력해 주세요.")
    if len(text) > MAX_CONTENT:
        raise ApiError(400, "TOO_LONG", f"{MAX_CONTENT}자까지 쓸 수 있어요.")
    return text


def nickname(value: str) -> str:
    text = value.strip() or "익명"
    if len(text) > 10:
        raise ApiError(400, "BAD_NICKNAME", "닉네임은 10자까지 쓸 수 있어요.")
    return text


def password(value: str) -> str:
    if not 4 <= len(value) <= 20:
        raise ApiError(400, "BAD_PASSWORD_LENGTH", "비밀번호는 4~20자로 정해 주세요.")
    return value


def ago(seconds: int) -> tuple:
    return ("gte", (datetime.now(timezone.utc) - timedelta(seconds=seconds)).isoformat())


def check_spam(table: str, author: str, text: str, interval: int):
    if interval and store.count(table, {"author_hash": author, "created_at": ago(interval)}):
        raise ApiError(429, "TOO_FAST", f"{interval}초 뒤에 다시 올려 주세요.")
    if store.count(table, {"author_hash": author, "content": text, "created_at": ago(600)}):
        raise ApiError(400, "DUPLICATE", "같은 내용을 방금 올렸어요.")


def verify_owner(row: dict, given: str, visitor: str):
    """비밀번호 확인. 10분 안에 5번 틀리면 차단한다."""
    store.delete("password_failures", {"visitor_hash": visitor, "created_at": ("lt", ago(600)[1])})
    if store.count("password_failures", {"visitor_hash": visitor, "created_at": ago(600)}) >= 5:
        raise ApiError(429, "LOCKED", "비밀번호를 여러 번 틀렸어요. 10분 뒤에 다시 시도해 주세요.")
    if not security.check_password(given, row["password_hash"]):
        store.insert("password_failures", {"visitor_hash": visitor})
        raise ApiError(403, "WRONG_PASSWORD", "비밀번호가 맞지 않아요.")
