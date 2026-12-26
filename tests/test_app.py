import unittest

from fastapi.testclient import TestClient

from app.main import app
from app.normalize import normalize_all
from app.registry import PLATFORM_DIR
from app.runner import parse_output


class AllInOneTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.added = []

    def tearDown(self):
        for path in self.added:
            path.unlink(missing_ok=True)

    def add(self, name, code):
        path = PLATFORM_DIR / f"{name}.py"
        path.write_text(code, encoding="utf-8")
        self.added.append(path)

    def results(self, **params):
        response = self.client.get("/api/search", params=params)
        self.assertEqual(response.status_code, 200)
        return {r["platform"]: r for r in response.json()["results"]}

    def test_both_sample_formats(self):
        found = self.results(q="mixer")
        amazon = found["amazon"]["products"][0]
        flipkart = found["flipkart"]["products"][0]
        self.assertEqual((amazon["price"], amazon["mrp"], amazon["discount"]), (1898, 4500, 58))
        self.assertEqual(len(amazon["colors"]), 5)
        self.assertEqual(len(amazon["images"]), 1)
        self.assertEqual(len(flipkart["images"]), 9)
        self.assertTrue(flipkart["images"][0].startswith("https://"))

    def test_new_file_is_picked_up_and_failures_are_isolated(self):
        self.add("zz_async", "async def search(q):\n    return [{'title': q, 'price': '₹1,299'}]\n")
        self.add("zz_crash", "def search(q):\n    raise RuntimeError('secret')\n")
        self.add("zz_slow", "import time\nTIMEOUT=0.2\ndef search(q):\n    time.sleep(1)\n    return []\n")
        self.add("zz_broken", "def search(:\n")
        found = self.results(q="kettle")
        self.assertEqual(found["zz_async"]["products"][0]["price"], 1299)
        for name in ("zz_crash", "zz_slow", "zz_broken"):
            self.assertEqual(found[name]["status"], "error")
        self.assertNotIn("secret", found["zz_crash"]["error"])
        self.assertEqual(found["amazon"]["status"], "ok")

    def test_bad_input(self):
        self.assertEqual(self.client.get("/api/search?q=%20").status_code, 422)
        self.assertEqual(self.client.get("/api/search?q=--help").status_code, 422)
        self.assertEqual(self.client.get("/api/search?q=a&platform=nope").status_code, 404)

    def test_unsafe_links_are_dropped(self):
        product = normalize_all([{"name": "x", "url": "javascript:alert(1)"}], "p")[0]
        self.assertIsNone(product["url"])

    def test_printed_json_with_log_lines(self):
        self.assertEqual(parse_output('[INFO] start\n[{"name": "a"}]\ndone\n'), [{"name": "a"}])


if __name__ == "__main__":
    unittest.main()
