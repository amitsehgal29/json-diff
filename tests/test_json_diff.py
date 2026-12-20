import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import json_diff


def run(args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = json_diff.main(args)
    return code, out.getvalue(), err.getvalue()


class JsonDiffTests(unittest.TestCase):
    def test_sample_documents(self):
        code, out, err = run([str(ROOT / "samples" / "before.json"), str(ROOT / "samples" / "after.json")])
        self.assertEqual(code, 1)
        summary = json.loads(err)
        self.assertEqual(summary["status"], "different")
        self.assertGreater(summary["differences"], 0)
        self.assertIn("changed\t/owner", out)
        self.assertIn("added\t/schedule", out)
        self.assertIn("removed\t/tags/tier", out)
        self.assertIn("added\t/sources/2", out)

    def test_identical(self):
        path = str(ROOT / "samples" / "before.json")
        code, out, err = run([path, path])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip().splitlines(), ["op\tpath\tbefore\tafter"])
        self.assertEqual(json.loads(err)["status"], "identical")

    def test_root_scalar_change(self):
        changes = json_diff.compare(1, 2)
        self.assertEqual(changes, [{"op": "changed", "path": "/", "before": 1, "after": 2}])

    def test_type_change(self):
        changes = json_diff.compare({"n": 1}, {"n": "1"})
        self.assertEqual(changes[0]["op"], "changed")
        self.assertEqual(changes[0]["path"], "/n")

    def test_bool_is_not_number(self):
        changes = json_diff.compare(True, 1)
        self.assertEqual(changes[0]["op"], "changed")

    def test_int_and_float_equal_value(self):
        self.assertEqual(json_diff.compare(1, 1.0), [])

    def test_escaped_key(self):
        changes = json_diff.compare({"a/b": 1}, {"a/b": 2})
        self.assertEqual(changes[0]["path"], "/a~1b")

    def test_array_shrink(self):
        changes = json_diff.compare([1, 2, 3], [1])
        self.assertEqual([c["op"] for c in changes], ["removed", "removed"])
        self.assertEqual(changes[0]["path"], "/1")

    def test_missing_file(self):
        code, _, err = run([str(ROOT / "samples" / "missing.json"), str(ROOT / "samples" / "after.json")])
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_invalid_json(self):
        bad = ROOT / "tests" / "bad.json"
        bad.write_text("{", encoding="utf-8")
        try:
            code, _, err = run([str(bad), str(ROOT / "samples" / "after.json")])
        finally:
            bad.unlink()
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_cli_process(self):
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "json_diff.py"),
                str(ROOT / "samples" / "before.json"),
                str(ROOT / "samples" / "after.json"),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertTrue(proc.stdout.startswith("op\tpath\tbefore\tafter\n"))


if __name__ == "__main__":
    unittest.main()
