import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("evaluation_ledger", ROOT / "tools/ledger.py")
ledger = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ledger)

class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "evaluation"
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns("__pycache__"))
        self.folder = self.root / "projects/Trends/records"

    def mutate(self, filename, change):
        p = self.folder / filename
        r = json.loads(p.read_text())
        change(r)
        p.write_text(json.dumps(r))
        return r

    def test_seed(self):
        rows, live = ledger.validate(self.root)
        self.assertEqual(len(rows), len(live))
        self.assertGreaterEqual(len(rows), 12)

    def test_unknown_not_zero(self):
        self.mutate("measure-lead-time-initial.json", lambda r: r["data"].update(value=0))
        with self.assertRaises(ValueError):
            ledger.validate(self.root)

    def test_dangling_reference(self):
        self.mutate("eval-initial.json", lambda r: r["evidence_ids"].append("missing-record"))
        with self.assertRaises(ValueError):
            ledger.validate(self.root)

    def test_duplicate_key(self):
        r = json.loads((self.folder / "obs-pin-unknown.json").read_text())
        r["id"] = "duplicate-observation"
        (self.folder / "duplicate-observation.json").write_text(json.dumps(r))
        with self.assertRaises(ValueError):
            ledger.validate(self.root)

    def test_correction(self):
        r = json.loads((self.folder / "obs-pin-unknown.json").read_text())
        r.update(id="correction-observation", supersedes=r["id"], observed_at="2026-12-12T12:26:00+09:00")
        (self.folder / "correction-observation.json").write_text(json.dumps(r))
        rows, live = ledger.validate(self.root)
        self.assertEqual(len(rows), len(live) + 1)
        self.assertNotIn("obs-pin-unknown", {x["id"] for x in live})

    def test_schema_rejects_unknown_field(self):
        self.mutate("eval-initial.json", lambda r: r.update(unexpected=True))
        with self.assertRaises(ValueError):
            ledger.validate(self.root)

if __name__ == "__main__":
    unittest.main()
