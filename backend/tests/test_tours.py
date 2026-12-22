import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import tour_sync  # noqa: E402
from test_reviews import Server  # noqa: E402


class RowTest(unittest.TestCase):
    ITEM = {"contentid": "1", "contenttypeid": "12", "title": "곳", "lDongRegnCd": "51",
            "firstimage": "http://a/b.jpg"}

    def test_region_and_https(self):
        row = tour_sync.to_row(self.ITEM)
        self.assertEqual((row["areacode"], row["firstimage"], row["tel"]), ("32", "https://a/b.jpg", ""))

    def test_unknown_region_or_type_is_skipped(self):
        self.assertIsNone(tour_sync.to_row({**self.ITEM, "lDongRegnCd": "99"}))
        self.assertIsNone(tour_sync.to_row({**self.ITEM, "contenttypeid": "32"}))


class CorsTest(unittest.TestCase):
    def test_only_allowed_origin(self):
        import urllib.request
        server = Server(8767, 0)
        self.addCleanup(server.stop)

        def allowed(origin):
            request = urllib.request.Request(server.base + "/api/status", headers={"Origin": origin})
            with urllib.request.urlopen(request) as res:
                return res.headers.get("Access-Control-Allow-Origin")

        self.assertEqual(allowed("http://localhost:5173"), "http://localhost:5173")
        self.assertIsNone(allowed("https://evil.example"))


if __name__ == "__main__":
    unittest.main()
