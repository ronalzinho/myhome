from fastapi import APIRouter, Query, Request
from pydantic import BaseModel

from app import config, runtime
from app.db import Conflict, now_iso, store
from app.errors import ApiError
from app.routers.tours import must_find
from app.services import review_rules as rules
from app.services import security

router = APIRouter(prefix="/api", tags=["후기·댓글"])


class NewPost(BaseModel):
    nickname: str = ""
    password: str
    content: str


class Edit(BaseModel):
    password: str
    content: str


class Password(BaseModel):
    password: str


class Report(BaseModel):
    reason: str


def visitor(request: Request) -> str:
    # Workers 에서는 Cloudflare 가 넣어 주는 방문자 IP 헤더를 쓴다.
    if runtime.IS_WORKER:
        return security.visitor_hash(request.headers.get("cf-connecting-ip", ""))
    return security.visitor_hash(request.client.host if request.client else "")


def public(row: dict) -> dict:
    """비밀번호 해시와 작성자 해시는 응답에 넣지 않는다."""
    keys = ("id", "nickname", "content", "created_at", "updated_at", "like_count", "comment_count")
    return {k: row[k] for k in keys if k in row}


def visible(table: str, item_id: int) -> dict:
    rows = store.select(table, {"id": item_id, "deleted_at": None, "is_hidden": False}, limit=1)
    if not rows:
        raise ApiError(404, "NOT_FOUND", "삭제되었거나 없는 글이에요.")
    if table == "comments":
        visible("reviews", rows[0]["review_id"])
    return rows[0]


@router.get("/tours/{contentid}/reviews")
def list_reviews(contentid: str, request: Request, sort: str = "latest",
                 page: int = Query(1, ge=1), size: int = Query(10, ge=1, le=50)):
    must_find(contentid)
    where = {"contentid": contentid, "deleted_at": None, "is_hidden": False}
    order = [("like_count", True)] if sort == "likes" else []
    order += [("created_at", True), ("id", True)]
    rows = store.select("reviews", where, order, size, (page - 1) * size)
    liked = set()
    if rows:
        mine = {"visitor_hash": visitor(request), "review_id": ("in", [r["id"] for r in rows])}
        liked = {like["review_id"] for like in store.select("review_likes", mine)}
    return {"items": [{**public(r), "liked": r["id"] in liked} for r in rows], "total": store.count("reviews", where)}


def create(table: str, post: NewPost, request: Request, interval: int, extra: dict) -> dict:
    text, name, secret = rules.content(post.content), rules.nickname(post.nickname), rules.password(post.password)
    author = visitor(request)
    rules.check_spam(table, author, text, interval)
    row = {**extra, "nickname": name, "content": text,
           "password_hash": security.hash_password(secret), "author_hash": author}
    return public(store.insert(table, row))


def edit(table: str, item_id: int, body: Edit, request: Request) -> dict:
    row = visible(table, item_id)
    text = rules.content(body.content)
    rules.verify_owner(row, body.password, visitor(request))
    return public(store.update(table, {"id": item_id}, {"content": text, "updated_at": now_iso()})[0])


def remove(table: str, item_id: int, body: Password, request: Request) -> dict:
    row = visible(table, item_id)
    rules.verify_owner(row, body.password, visitor(request))
    # 행은 지우지 않고 삭제 표시만 한다.
    store.update(table, {"id": item_id}, {"deleted_at": now_iso(), "deleted_by": "author"})
    return {"deleted": True}


def report(table: str, column: str, item_id: int, body: Report, request: Request) -> dict:
    visible(table, item_id)
    reason = body.reason.strip()
    if not 1 <= len(reason) <= 100:
        raise ApiError(400, "BAD_REASON", "신고 사유를 1~100자로 적어 주세요.")
    try:
        store.insert("reports", {column: item_id, "visitor_hash": visitor(request), "reason": reason})
    except Conflict:
        raise ApiError(409, "ALREADY_REPORTED", "이미 신고한 글이에요.") from None
    return {"reported": True}


@router.post("/tours/{contentid}/reviews", status_code=201)
def create_review(contentid: str, post: NewPost, request: Request):
    must_find(contentid)
    return create("reviews", post, request, config.REVIEW_INTERVAL_SEC, {"contentid": contentid})


@router.patch("/reviews/{item_id}")
def edit_review(item_id: int, body: Edit, request: Request):
    return edit("reviews", item_id, body, request)


@router.post("/reviews/{item_id}/delete")
def delete_review(item_id: int, body: Password, request: Request):
    return remove("reviews", item_id, body, request)


@router.post("/reviews/{item_id}/like")
def toggle_like(item_id: int, request: Request):
    visible("reviews", item_id)
    mine = {"review_id": item_id, "visitor_hash": visitor(request)}
    try:
        store.insert("review_likes", mine)
        liked = True
    except Conflict:
        store.delete("review_likes", mine)
        liked = False
    return {"liked": liked, "like_count": visible("reviews", item_id)["like_count"]}


@router.get("/reviews/{item_id}/comments")
def list_comments(item_id: int):
    visible("reviews", item_id)
    where = {"review_id": item_id, "deleted_at": None, "is_hidden": False}
    return {"items": [public(r) for r in store.select("comments", where, [("created_at", False), ("id", False)])]}


@router.post("/reviews/{item_id}/comments", status_code=201)
def create_comment(item_id: int, post: NewPost, request: Request):
    visible("reviews", item_id)
    return create("comments", post, request, config.COMMENT_INTERVAL_SEC, {"review_id": item_id})


@router.patch("/comments/{item_id}")
def edit_comment(item_id: int, body: Edit, request: Request):
    return edit("comments", item_id, body, request)


@router.post("/comments/{item_id}/delete")
def delete_comment(item_id: int, body: Password, request: Request):
    return remove("comments", item_id, body, request)


@router.post("/reviews/{item_id}/report")
def report_review(item_id: int, body: Report, request: Request):
    return report("reviews", "review_id", item_id, body, request)


@router.post("/comments/{item_id}/report")
def report_comment(item_id: int, body: Report, request: Request):
    return report("comments", "comment_id", item_id, body, request)
