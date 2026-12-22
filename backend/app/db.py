"""저장소. Supabase 설정이 있으면 Supabase(REST), 없으면 서버를 끄면 사라지는 메모리 저장소를 쓴다.

where 값: 그대로면 같다, None 이면 비어 있음, ("gte", 값), ("lt", 값), ("in", [값, ...])
order 값: [("컬럼", 내림차순 여부), ...]
"""

import json
import threading
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from app import config
from app.errors import ApiError


class Conflict(Exception):
    """중복 금지 조건에 걸림."""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class SupabaseStore:
    name = "supabase"

    def _request(self, method, table, params=(), body=None, prefer=""):
        url = f"{config.SUPABASE_URL}/rest/v1/{table}"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        headers = {"apikey": config.SUPABASE_SECRET_KEY, "Content-Type": "application/json", "User-Agent": "myhome-backend"}
        # 예전 방식(JWT) 키만 Authorization 헤더도 필요하다.
        if config.SUPABASE_SECRET_KEY.startswith("eyJ"):
            headers["Authorization"] = f"Bearer {config.SUPABASE_SECRET_KEY}"
        if prefer:
            headers["Prefer"] = prefer
        data = None if body is None else json.dumps(body).encode()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data, headers, method=method), timeout=10) as res:
                text = res.read().decode()
                return (json.loads(text) if text else []), res.headers.get("Content-Range", "")
        except urllib.error.HTTPError as error:
            if error.code == 409:
                raise Conflict from None
            print(f"Supabase {method} {table} 실패: {error.code} {error.read().decode(errors='replace')[:300]}")
        except (urllib.error.URLError, TimeoutError) as error:
            print(f"Supabase 연결 실패: {error}")
        raise ApiError(502, "DB_ERROR", "저장소에 연결하지 못했어요. 잠시 뒤 다시 시도해 주세요.")

    @staticmethod
    def _filters(where):
        params = []
        for column, value in (where or {}).items():
            if value is None:
                params.append((column, "is.null"))
            elif isinstance(value, tuple) and value[0] == "in":
                params.append((column, "in.(%s)" % ",".join(f'"{v}"' for v in value[1])))
            elif isinstance(value, tuple):
                params.append((column, f"{value[0]}.{value[1]}"))
            else:
                params.append((column, f"eq.{str(value).lower() if isinstance(value, bool) else value}"))
        return params

    def select(self, table, where=None, order=(), limit=None, offset=0):
        params = [("select", "*"), *self._filters(where)]
        if order:
            params.append(("order", ",".join(f"{c}.{'desc' if d else 'asc'}" for c, d in order)))
        if limit is not None:
            params.append(("limit", limit))
        if offset:
            params.append(("offset", offset))
        return self._request("GET", table, params)[0]

    def count(self, table, where=None):
        params = [("select", "*"), ("limit", 0), *self._filters(where)]
        content_range = self._request("GET", table, params, prefer="count=exact")[1]
        return int(content_range.rsplit("/", 1)[-1])

    def insert(self, table, row):
        return self._request("POST", table, body=row, prefer="return=representation")[0][0]

    def upsert(self, table, rows, key):
        self._request("POST", table, [("on_conflict", key)], rows, "resolution=merge-duplicates")

    def update(self, table, where, values):
        return self._request("PATCH", table, self._filters(where), values, "return=representation")[0]

    def delete(self, table, where):
        return self._request("DELETE", table, self._filters(where), prefer="return=representation")[0]


class MemoryStore:
    """개발·테스트용. DB의 기본값, 중복 금지, 트리거를 흉내 낸다."""

    name = "memory"
    DEFAULTS = {
        "reviews": {"like_count": 0, "comment_count": 0, "report_count": 0, "is_hidden": False,
                    "updated_at": None, "deleted_at": None, "deleted_by": None},
        "comments": {"report_count": 0, "is_hidden": False, "updated_at": None, "deleted_at": None, "deleted_by": None},
        "reports": {"review_id": None, "comment_id": None},
    }
    UNIQUE = {
        "review_likes": [("review_id", "visitor_hash")],
        "reports": [("review_id", "visitor_hash"), ("comment_id", "visitor_hash")],
    }

    def __init__(self):
        self.tables: dict[str, list[dict]] = {}
        self.next_id = 0
        self.lock = threading.RLock()

    @staticmethod
    def _match(row, where):
        for column, value in (where or {}).items():
            actual = row.get(column)
            if isinstance(value, tuple) and value[0] == "in":
                if actual not in value[1]:
                    return False
            elif isinstance(value, tuple):
                if actual is None or (actual < value[1]) != (value[0] == "lt"):
                    return False
            elif actual != value:
                return False
        return True

    def _rows(self, table, where):
        return [r for r in self.tables.get(table, []) if self._match(r, where)]

    def select(self, table, where=None, order=(), limit=None, offset=0):
        with self.lock:
            rows = self._rows(table, where)
            for column, desc in reversed(order):
                rows.sort(key=lambda r: r[column], reverse=desc)
            end = None if limit is None else offset + limit
            return [dict(r) for r in rows[offset:end]]

    def count(self, table, where=None):
        with self.lock:
            return len(self._rows(table, where))

    def insert(self, table, row):
        with self.lock:
            new = {**self.DEFAULTS.get(table, {}), "created_at": now_iso(), **row}
            for columns in self.UNIQUE.get(table, []):
                if all(new.get(c) is not None for c in columns) and self._rows(table, {c: new[c] for c in columns}):
                    raise Conflict
            if table != "review_likes":
                self.next_id += 1
                new["id"] = self.next_id
            self.tables.setdefault(table, []).append(new)
            self._after(table, new, 1)
            return dict(new)

    def update(self, table, where, values):
        with self.lock:
            rows = self._rows(table, where)
            for row in rows:
                row.update(values)
                if table == "comments":
                    self._count_comments(row["review_id"])
            return [dict(r) for r in rows]

    def delete(self, table, where):
        with self.lock:
            rows = self._rows(table, where)
            for row in rows:
                self.tables[table].remove(row)
                self._after(table, row, -1)
            return rows

    def _count_comments(self, review_id):
        for review in self._rows("reviews", {"id": review_id}):
            review["comment_count"] = len(self._rows("comments", {"review_id": review_id, "deleted_at": None, "is_hidden": False}))

    def _after(self, table, row, delta):
        if table == "review_likes":
            for review in self._rows("reviews", {"id": row["review_id"]}):
                review["like_count"] += delta
        elif table == "comments":
            self._count_comments(row["review_id"])
        elif table == "reports" and delta > 0:
            target = "reviews" if row["review_id"] is not None else "comments"
            for item in self._rows(target, {"id": row["review_id"] or row["comment_id"]}):
                item["report_count"] += 1
                item["is_hidden"] = item["is_hidden"] or item["report_count"] >= 5
                if target == "comments":
                    self._count_comments(item["review_id"])


store = SupabaseStore() if config.USE_SUPABASE else MemoryStore()
