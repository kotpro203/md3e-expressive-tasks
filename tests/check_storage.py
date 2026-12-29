import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "contents/ui"))
from save_tasks import update


class StorageTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "tasks.json"
        self.path.write_text('{"tasks":[{"text":"old","done":false}]}')

    def edit(self, op, key, **kwargs):
        update(self.path, {"edits": [dict(op=op, taskId=key, **kwargs)]})

    def test_concurrent_writers(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            writes = [pool.submit(self.edit, "add", str(i), text="same") for i in range(24)]
            writes.append(pool.submit(self.edit, "set", "legacy-0", done=True))
            for write in writes:
                write.result()
        rows = json.loads(self.path.read_text())["tasks"]
        self.assertEqual(len(rows), 25)
        self.assertTrue(rows[0]["done"])
        self.edit("remove", "1")
        self.edit("set", "1", done=True)
        self.edit("add", "2", text="same")
        rows = json.loads(self.path.read_text())["tasks"]
        self.assertEqual(len(rows), 24)
        self.assertNotIn("1", [row["taskId"] for row in rows])

    def test_corruption(self):
        self.path.write_text("{bad")
        with self.assertRaises(ValueError):
            self.edit("remove", "legacy-0")
        self.assertEqual(self.path.read_text(), "{bad")
        update(self.path, {"recover": True, "fallback": {"tasks": []}, "edits": []})
        self.assertEqual(self.path.with_suffix(".json.bak").read_text(), "{bad")

    def test_invalid_rows_and_ids_can_recover_via_cli(self):
        helper = Path(__file__).resolve().parents[1] / "contents/ui/save_tasks.py"
        request = self.path.with_name("request.json")
        request.write_text(json.dumps({
            "recover": True,
            "fallback": {"tasks": [{"taskId": "old", "text": "old", "done": False}]},
            "edits": [{"op": "set", "taskId": "old", "done": True}],
        }))
        for invalid in (
            [{"text": "valid"}, None],
            [{"text": "valid"}, {"text": 42}],
            [{"taskId": "a", "text": "first"}, {"taskId": "a", "text": "second"}],
            [{"taskId": 123, "text": "bad ID"}],
        ):
            with self.subTest(invalid=invalid):
                raw = json.dumps({"tasks": invalid})
                self.path.write_text(raw)
                with self.assertRaises(ValueError):
                    self.edit("add", "new", text="new")
                self.assertEqual(self.path.read_text(), raw)
                subprocess.run([sys.executable, "-B", str(helper), str(self.path), str(request)],
                               check=True, capture_output=True)
                self.assertEqual(self.path.with_suffix(".json.bak").read_text(), raw)
                self.assertEqual(json.loads(self.path.read_text())["tasks"],
                                 [{"taskId": "old", "text": "old", "done": True}])

    def test_invalid_fallback_keeps_original_and_previous_backup(self):
        self.path.write_text("{bad")
        backup = self.path.with_suffix(".json.bak")
        backup.write_text("previous backup")
        with self.assertRaises(ValueError):
            update(self.path, {"recover": True, "fallback": {"tasks": [None]}, "edits": []})
        self.assertEqual(self.path.read_text(), "{bad")
        self.assertEqual(backup.read_text(), "previous backup")


if __name__ == "__main__":
    unittest.main()
