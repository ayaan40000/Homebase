#!/usr/bin/env python3
"""Pipeline tests: make_delta, sync privacy scan, consistency guard.

Stdlib unittest only. Run: python3 -m unittest discover -s tools -v
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from make_delta import atomic_write_text, compute_delta, update_history
from sync_data import privacy_scan

REPO = Path(__file__).resolve().parent.parent


def listing(url, price=270000, status="active", address=None):
    return {"url": url, "address": address or url, "price": price,
            "status": status}


class ComputeDelta(unittest.TestCase):
    def test_added_removed_price_status(self):
        prev = {"listings": [listing("a", 270000), listing("b", 280000)]}
        new = {"listings": [listing("a", 265000, "under-contract"),
                            listing("c", 260000)]}
        d = compute_delta(prev, new, "2026-12-30")
        self.assertEqual((d["previousCount"], d["currentCount"]), (2, 2))
        self.assertEqual([x["url"] for x in d["added"]], ["c"])
        self.assertEqual([x["url"] for x in d["removed"]], ["b"])
        self.assertEqual(d["priceChanged"][0]["change"], -5000)
        self.assertEqual(d["priceChanged"][0]["pct"], -1.85)
        self.assertEqual(d["statusChanged"][0]["to"], "under-contract")

    def test_duplicate_url_refused_not_collapsed(self):
        dup = {"listings": [listing("a"), listing("a")]}
        with self.assertRaises(ValueError):
            compute_delta(dup, {"listings": []}, "x")
        with self.assertRaises(ValueError):
            compute_delta({"listings": []}, dup, "x")

    def test_missing_url_refused(self):
        with self.assertRaises(ValueError):
            compute_delta({"listings": [{"address": "x"}]},
                          {"listings": []}, "x")

    def test_zero_prev_price_no_division_crash(self):
        d = compute_delta({"listings": [listing("a", 0)]},
                          {"listings": [listing("a", 270000)]}, "x")
        self.assertEqual(d["priceChanged"][0]["pct"], 0.0)

    def test_deterministic_order(self):
        prev = {"listings": []}
        new = {"listings": [listing("u2", address="Zeta St"),
                            listing("u1", address="Alpha St")]}
        d = compute_delta(prev, new, "x")
        self.assertEqual([x["address"] for x in d["added"]],
                         ["Alpha St", "Zeta St"])


class History(unittest.TestCase):
    def test_corrupt_history_refused_not_erased(self):
        with tempfile.TemporaryDirectory() as td:
            hist = Path(td) / "delta-history.json"
            hist.write_text("{not json")
            with self.assertRaises(ValueError):
                update_history({"generated": "2026-12-30"}, hist,
                               Path(td) / "app.json")
            self.assertEqual(hist.read_text(), "{not json")

    def test_dedupe_same_generated_and_cap(self):
        with tempfile.TemporaryDirectory() as td:
            hist, app = Path(td) / "h.json", Path(td) / "a.json"
            for day in ("2026-12-01", "2026-12-02", "2026-12-02"):
                kept = update_history({"generated": day}, hist, app, cap=12)
            self.assertEqual(kept, 2)
            self.assertEqual(json.loads(app.read_text()),
                             json.loads(hist.read_text()))


class AtomicWrite(unittest.TestCase):
    def test_write_and_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sub" / "f.json"
            atomic_write_text(p, "one")
            atomic_write_text(p, "two")
            self.assertEqual(p.read_text(), "two")
            self.assertEqual(list(p.parent.glob("*.tmp*")), [])


class PrivacyScan(unittest.TestCase):
    def test_allowlisted_inspector_number_only(self):
        self.assertEqual(privacy_scan("call 832-812-9675"), [])
        self.assertTrue(privacy_scan("call 832-555-0100"))
        self.assertTrue(privacy_scan("mail someone@example.com"))
        self.assertTrue(privacy_scan("1020 Brand Lane"))


class ConsistencyGuard(unittest.TestCase):
    def test_current_repo_data_passes(self):
        r = subprocess.run(
            [sys.executable, str(REPO / "tools/check_consistency.py")],
            capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("OK:", r.stdout)


if __name__ == "__main__":
    unittest.main()
