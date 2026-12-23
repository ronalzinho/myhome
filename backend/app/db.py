"""저장소. DATABASE_URL 이 있으면 Neon(HTTP), 없으면 서버를 끄면 사라지는 메모리 저장소를 쓴다.

where 값: 그대로면 같다, None 이면 비어 있음, ("gte", 값), ("lt", 값), ("in", [값, ...])
order 값: [("컬럼", 내림차순 여부), ...]
"""

import json
import re
import threading
import urllib.parse
from datetime import datetime, timezone

from app import config, runtime
from app.errors import ApiError


class Conflict(Exception):
    """중복 금지 조건에 걸림."""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class NeonStore:
    """Neon Postgres. Workers 에는 소켓이 없어 DB 드라이버 대신 Neon 의 SQL-over-HTTP 를 쓴다."""

    name = "neon"

    def _sql(self, query, params=()):
        """rows 를 돌려주는 SQL 한 문장을 실행한다."""
        host = urllib.parse.urlsplit(config.DATABASE_URL).hostname or ""
        url = "https://" + re.sub(r"^[^.]+\.", "api.", host) + "/sql"
        headers = {"Neon-Connection-String": config.DATABASE_URL, "Content-Type": "application/json",
                   "User-Agent": "myhome-backend"}
        body = json.dumps({"query": query, "params": list(params)}).encode()
        try:
            status, text, _ = runtime.http("POST", url, headers, body)
            if status < 400:
                return json.loads(text)["rows"]
            if '"23505"' in text:
                raise Conflict
            print(f"Neon 실패: {status} {text[:300]}")
        except runtime.NetworkError:
            print("Neon 연결 실패")
        raise ApiError(502, "DB_ERROR", "저장소에 연결하지 못했어요. 잠시 뒤 다시 시도해 주세요.")

    def _json(self, query, params=()):
        """결과 행 전체를 JSON 배열 하나로 받는다. 숫자·시각·jsonb 모양이 그대로 유지된다."""
        value = self._sql(query, params)[0]["j"]
        return json.loads(value) if isinstance(value, str) else value

    @staticmethod
    def _name(identifier):
        if not re.fullmatch(r"[a-z_0-9]+", identifier):
            raise ValueError(identifier)
        return f'"{identifier}"'

    def _where(self, table, where, params):
        """params 뒤에 값을 덧붙이고 WHERE 절을 돌려준다."""
        def place(value):
            params.append(value)
            return f"${len(params)}"

        parts = []
        for column, value in (where or {}).items():
            col = f"{self._name(table)}.{self._name(column)}"
            if value is None:
                parts.append(f"{col} is null")
            elif isinstance(value, tuple) and value[0] == "in":
                marks = ",".join(place(v) for v in value[1])
                parts.append(f"{col} in ({marks})" if marks else "false")
            elif isinstance(value, tuple):
                parts.append(f"{col} {dict(gte='>=', lt='<')[value[0]]} {place(value[1])}")
            else:
                parts.append(f"{col} = {place(value)}")
        return " where " + " and ".join(parts) if parts else ""

    def select(self, table, where=None, order=(), limit=None, offset=0, columns="*"):
        params = []
        cols = "*" if columns == "*" else ",".join(self._name(c) for c in columns.split(","))
        query = f"select {cols} from {self._name(table)}" + self._where(table, where, params)
        if order:
            query += " order by " + ",".join(f"{self._name(c)} {'desc' if d else 'asc'}" for c, d in order)
        if limit is not None:
            query += f" limit {int(limit)}"
        if offset:
            query += f" offset {int(offset)}"
        return self._json(f"select coalesce(json_agg(t), '[]') as j from ({query}) t", params)

    def count(self, table, where=None):
        params = []
        query = f"select count(*) as n from {self._name(table)}" + self._where(table, where, params)
        return int(self._sql(query, params)[0]["n"])

    def _returning(self, statement, params):
        return self._json(f"with t as ({statement} returning *) select coalesce(json_agg(t), '[]') as j from t", params)

    def _insert_sql(self, table, columns):
        t, cols = self._name(table), ",".join(self._name(c) for c in columns)
        return f"insert into {t} ({cols}) select {cols} from json_populate_recordset(null::{t}, $1::json)"

    def insert(self, table, row):
        return self._returning(self._insert_sql(table, row), [json.dumps([row])])[0]

    def upsert(self, table, rows, key):
        if not rows:
            return
        changes = ",".join(f"{self._name(c)} = excluded.{self._name(c)}" for c in rows[0] if c != key)
        query = f"{self._insert_sql(table, rows[0])} on conflict ({self._name(key)}) do update set {changes}"
        self._returning(query, [json.dumps(rows)])

    def update(self, table, where, values):
        t = self._name(table)
        params = [json.dumps(values)]
        changes = ",".join(f"{self._name(c)} = s.{self._name(c)}" for c in values)
        query = f"update {t} set {changes} from json_populate_record(null::{t}, $1::json) s"
        return self._returning(query + self._where(table, where, params), params)

    def delete(self, table, where):
        params = []
        query = f"delete from {self._name(table)}" + self._where(table, where, params)
        return self._returning(query, params)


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

    def select(self, table, where=None, order=(), limit=None, offset=0, columns="*"):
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


# Workers 인지는 import 시점에도 알 수 있고, 키 값은 요청할 때 읽는다.
store = NeonStore() if config.USE_DB else MemoryStore()
