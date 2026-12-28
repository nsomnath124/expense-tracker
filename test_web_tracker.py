import os
import tempfile
import threading
import unittest
from http.server import HTTPServer
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

import tracker
import web_tracker


class NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class TestWebTracker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.orig_cwd = os.getcwd()
        cls.temp_dir = tempfile.TemporaryDirectory()
        os.chdir(cls.temp_dir.name)

        cls.server = HTTPServer(("127.0.0.1", 0), web_tracker.ExpenseHandler)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"

        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.no_redirect = build_opener(NoRedirectHandler)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)
        os.chdir(cls.orig_cwd)
        cls.temp_dir.cleanup()

    def setUp(self):
        for path in ("expenses.json", "budget.json", "expenses_report.csv"):
            if os.path.exists(path):
                os.remove(path)

    def _post(self, path, data):
        encoded = urlencode(data).encode("utf-8")
        req = Request(f"{self.base_url}{path}", data=encoded, method="POST")
        try:
            return self.no_redirect.open(req)
        except HTTPError as err:
            return err

    def test_get_home_page_renders(self):
        with urlopen(f"{self.base_url}/") as resp:
            body = resp.read().decode("utf-8")
            self.assertEqual(resp.status, 200)
            self.assertIn("Expense Tracker", body)
            self.assertIn("Monthly Budget", body)
            self.assertIn("No matching expenses found.", body)

    def test_post_budget_sets_limit_and_renders_progress_bar(self):
        resp = self._post("/budget", {"limit": "100"})
        self.assertEqual(resp.code, 303)
        self.assertIn("Monthly+budget+updated", resp.headers["Location"])

        self._post("/add", {"amount": "85", "category": "food", "note": "Groceries"})
        with urlopen(f"{self.base_url}/") as home:
            body = home.read().decode("utf-8")
            self.assertIn("progress-track", body)
            self.assertIn("bar-warn", body)
            self.assertIn("WARNING:", body)

    def test_post_add_edit_delete_lifecycle(self):
        add_resp = self._post("/add", {"amount": "15.50", "category": "food", "note": "Lunch"})
        self.assertEqual(add_resp.code, 303)
        self.assertEqual(len(tracker.load_expenses()), 1)

        edit_resp = self._post("/edit", {"id": "1", "amount": "20.00", "category": "dining", "note": "Dinner"})
        self.assertEqual(edit_resp.code, 303)
        updated = tracker.load_expenses()[0]
        self.assertEqual(updated["amount"], 20.00)
        self.assertEqual(updated["category"], "dining")
        self.assertEqual(updated["note"], "Dinner")

        del_resp = self._post("/delete", {"id": "1"})
        self.assertEqual(del_resp.code, 303)
        self.assertEqual(len(tracker.load_expenses()), 0)

    def test_get_search_and_category_filter(self):
        self._post("/add", {"amount": "12", "category": "food", "note": "Tacos"})
        self._post("/add", {"amount": "40", "category": "bills", "note": "Internet"})

        with urlopen(f"{self.base_url}/?q=taco&category=food") as resp:
            body = resp.read().decode("utf-8")
            self.assertEqual(resp.status, 200)
            self.assertIn("Tacos", body)
            self.assertNotIn("Internet", body)

    def test_get_export_csv(self):
        self._post("/add", {"amount": "9.99", "category": "other", "note": "Notebook"})
        with urlopen(f"{self.base_url}/export") as resp:
            csv_text = resp.read().decode("utf-8")
            self.assertEqual(resp.status, 200)
            self.assertIn("text/csv", resp.headers["Content-Type"])
            self.assertIn("Notebook", csv_text)

    def test_unknown_route_returns_404(self):
        with self.assertRaises(HTTPError) as ctx:
            urlopen(f"{self.base_url}/does-not-exist")
        self.assertEqual(ctx.exception.code, 404)


if __name__ == "__main__":
    unittest.main()
