import contextlib
import io
import os
import tempfile
import unittest

from export_open_requests import filter_open_unique, main

EXPECTED_CSV = 'id,title\nR1,Check meter\nR3,"Review pump, then log"\n'


class ExportOpenRequestsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.output = os.path.join(self._tmp.name, "open_requests.csv")

    def tearDown(self):
        self._tmp.cleanup()

    def read_output(self):
        with open(self.output, encoding="utf-8", newline="") as f:
            return f.read()

    def test_exports_expected_csv(self):
        with contextlib.redirect_stdout(io.StringIO()):
            code = main(["--output", self.output])
        self.assertEqual(code, 0)
        self.assertEqual(self.read_output(), EXPECTED_CSV)

    def test_page2_503_fails_and_keeps_existing_csv(self):
        sentinel = "old,data\n"
        with open(self.output, "w", encoding="utf-8", newline="") as f:
            f.write(sentinel)

        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = main(["--output", self.output, "--simulate-503"])

        self.assertEqual(code, 1)
        self.assertIn("/requests?page=2", stderr.getvalue())
        self.assertIn("503", stderr.getvalue())
        self.assertEqual(self.read_output(), sentinel)

    def test_filter_open_unique(self):
        items = [
            {"id": "A", "title": "closed first", "status": "closed"},
            {"id": "B", "title": "wrong case", "status": "Open"},
            {"id": "C", "title": "padded", "status": " open"},
            {"id": "A", "title": "first open A", "status": "open"},
            {"id": "D", "title": "D", "status": "open"},
            {"id": "A", "title": "duplicate A", "status": "open"},
        ]
        result = filter_open_unique(items)
        self.assertEqual(
            [(r["id"], r["title"]) for r in result],
            [("A", "first open A"), ("D", "D")],
        )


if __name__ == "__main__":
    unittest.main()
