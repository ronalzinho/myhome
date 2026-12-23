"""메모리 저장소로 서버를 띄워 실제 HTTP 로 후기 규칙을 확인한다.

실행: backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests
"""

import json
import os
import subprocess
import sys
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
ADMIN = "test-admin-key"


class Server:
    def __init__(self, port, interval):
        env = {**os.environ, "SUPABASE_URL": "", "SUPABASE_SECRET_KEY": "", "ADMIN_KEY": ADMIN,
               "REVIEW_INTERVAL_SEC": str(interval), "COMMENT_INTERVAL_SEC": "0"}
        self.base = f"http://127.0.0.1:{port}"
        self.process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--app-dir", str(BACKEND), "--port", str(port)],
            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                self.call("GET", "/api/status")
                return
            except urllib.error.URLError:
                time.sleep(0.1)
        raise RuntimeError("서버가 켜지지 않았어요")

    def call(self, method, path, body=None, headers=None):
        data = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(self.base + path, data, {"Content-Type": "application/json", **(headers or {})}, method=method)
        try:
            with urllib.request.urlopen(request) as res:
                return res.status, json.load(res)
        except urllib.error.HTTPError as error:
            return error.code, json.load(error)

    def stop(self):
        self.process.terminate()
        self.process.wait()


class ReviewTest(unittest.TestCase):
    def setUp(self):
        self.server = Server(8765, 0)
        self.addCleanup(self.server.stop)

    def post(self, content, path="/api/tours/126508/reviews"):
        return self.server.call("POST", path, {"password": "1234", "content": content})

    def listed(self):
        return self.server.call("GET", "/api/tours/126508/reviews")[1]

    def test_content_rules(self):
        self.assertEqual(self.post("")[0], 400)
        self.assertEqual(self.post("   \n ")[0], 400)
        self.assertEqual(self.post("가" * 201)[0], 400)
        status, review = self.post("가" * 200)
        self.assertEqual(status, 201)
        self.assertNotIn("password_hash", review)
        self.assertNotIn("author_hash", self.listed()["items"][0])
        self.assertEqual(self.post("가" * 200)[1]["code"], "DUPLICATE")

    def test_edit_delete_and_soft_delete(self):
        review = self.post("좋았어요")[1]
        url = f"/api/reviews/{review['id']}"
        self.assertEqual(self.server.call("PATCH", url, {"password": "0000", "content": "x"})[0], 403)
        self.assertEqual(self.server.call("PATCH", url, {"password": "1234", "content": "고침"})[0], 200)
        self.assertEqual(self.server.call("POST", url + "/delete", {"password": "1234"})[0], 200)
        self.assertEqual(self.listed()["total"], 0)
        self.assertEqual(self.server.call("POST", url + "/like")[0], 404)
        kept = self.server.call("GET", "/api/admin/deleted", headers={"X-Admin-Key": ADMIN})[1]
        self.assertEqual(kept["reviews"][0]["deleted_by"], "author")
        self.server.call("POST", f"/api/admin/reviews/{review['id']}/restore", headers={"X-Admin-Key": ADMIN})
        self.assertEqual(self.listed()["total"], 1)

    def test_password_lock(self):
        url = f"/api/reviews/{self.post('잠금')[1]['id']}/delete"
        for _ in range(5):
            self.assertEqual(self.server.call("POST", url, {"password": "0000"})[0], 403)
        self.assertEqual(self.server.call("POST", url, {"password": "1234"})[0], 429)

    def test_like_comment_report(self):
        review = self.post("댓글 달아 주세요")[1]
        url = f"/api/reviews/{review['id']}"
        self.assertEqual(self.server.call("POST", url + "/like")[1], {"liked": True, "like_count": 1})
        self.assertEqual(self.server.call("POST", url + "/like")[1], {"liked": False, "like_count": 0})
        comment = self.post("댓글", url + "/comments")[1]
        self.assertEqual(self.listed()["items"][0]["comment_count"], 1)
        self.server.call("POST", f"/api/comments/{comment['id']}/delete", {"password": "1234"})
        self.assertEqual(self.listed()["items"][0]["comment_count"], 0)
        self.assertEqual(self.server.call("POST", url + "/report", {"reason": "광고"})[0], 200)
        self.assertEqual(self.server.call("POST", url + "/report", {"reason": "광고"})[0], 409)

    def test_admin_key_required(self):
        self.assertEqual(self.server.call("GET", "/api/admin/reports")[0], 403)


class RateLimitTest(unittest.TestCase):
    def test_second_review_within_30s(self):
        server = Server(8766, 30)
        self.addCleanup(server.stop)
        path = "/api/tours/126508/reviews"
        self.assertEqual(server.call("POST", path, {"password": "1234", "content": "하나"})[0], 201)
        self.assertEqual(server.call("POST", path, {"password": "1234", "content": "둘"})[0], 429)


if __name__ == "__main__":
    unittest.main()
