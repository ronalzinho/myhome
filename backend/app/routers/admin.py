import hmac
from typing import Literal

from fastapi import APIRouter, Depends, Header

from app import config
from app.db import now_iso, store
from app.errors import ApiError


def require_admin(x_admin_key: str = Header("")):
    if not config.ADMIN_KEY or not hmac.compare_digest(x_admin_key.encode(), config.ADMIN_KEY.encode()):
        raise ApiError(403, "NOT_ADMIN", "관리자 키가 맞지 않아요.")


router = APIRouter(prefix="/api/admin", tags=["관리자"], dependencies=[Depends(require_admin)])
Kind = Literal["reviews", "comments"]
SECRET = ("password_hash", "author_hash", "visitor_hash")


def strip(rows):
    return [{k: v for k, v in r.items() if k not in SECRET} for r in rows]


def change(kind: str, item_id: int, values: dict):
    rows = store.update(kind, {"id": item_id}, values)
    if not rows:
        raise ApiError(404, "NOT_FOUND", "없는 글이에요.")
    return strip(rows)[0]


@router.get("/reports")
def reports():
    return {"items": strip(store.select("reports", order=[("created_at", True)], limit=200))}


@router.get("/deleted")
def deleted():
    found = {}
    for kind in ("reviews", "comments"):
        rows = store.select(kind, order=[("created_at", True)], limit=500)
        found[kind] = strip([r for r in rows if r["deleted_at"]])
    return found


@router.post("/{kind}/{item_id}/restore")
def restore(kind: Kind, item_id: int):
    return change(kind, item_id, {"deleted_at": None, "deleted_by": None, "is_hidden": False, "report_count": 0})


@router.delete("/{kind}/{item_id}")
def delete(kind: Kind, item_id: int):
    """화면에서만 지운다. DB 행은 남는다."""
    return change(kind, item_id, {"deleted_at": now_iso(), "deleted_by": "admin"})
