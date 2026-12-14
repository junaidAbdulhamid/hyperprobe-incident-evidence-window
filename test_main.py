import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from main import audit

DEMO = Path(__file__).with_name("demo.json")


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(DEMO.read_text())
        self.rows = self.doc["observations"]

    def test_hold(self):
        self.assertEqual(audit(self.doc)["decision"], "HOLD")
        self.assertEqual(audit(self.doc)["missing"], ["west"])

    def test_reasons(self):
        self.assertEqual([r["reasons"] for r in audit(self.doc)["observations"]],
                         [[], ["outside_window"], ["wrong_revision"], ["unexpected_replica"]])

    def test_lower_inclusive(self):
        self.assertEqual(audit(self.doc)["covered"], ["east"])

    def test_upper_exclusive(self):
        self.rows[0]["at"] = self.doc["end"]
        self.assertEqual(audit(self.doc)["covered"], [])

    def test_timezone_equivalent(self):
        self.rows[1]["at"] = "2026-12-14T07:00:00-05:00"
        self.assertEqual(audit(self.doc)["decision"], "READY_FOR_REVIEW")

    def test_naive_rejected(self):
        self.rows[0]["at"] = "2026-12-14T12:04:00"
        with self.assertRaises(ValueError):
            audit(self.doc)

    def test_duplicate_observation(self):
        self.rows.append(copy.deepcopy(self.rows[0]))
        with self.assertRaises(ValueError):
            audit(self.doc)

    def test_distinct_observations_same_replica(self):
        self.rows[1]["replica"] = "east"
        self.rows[1]["at"] = self.doc["start"]
        self.assertEqual(audit(self.doc)["covered"], ["east"])

    def test_duplicate_replica(self):
        self.doc["replicas"].append("east")
        with self.assertRaises(ValueError):
            audit(self.doc)

    def test_inverted_window(self):
        self.doc["end"] = "2026-12-13T12:00:00Z"
        with self.assertRaises(ValueError):
            audit(self.doc)

    def test_no_observations(self):
        self.rows.clear()
        self.assertEqual(audit(self.doc)["missing"], ["east", "west"])

    def test_all_reasons_retained(self):
        self.rows[2].update(at=self.doc["end"], replica="south")
        self.assertEqual(audit(self.doc)["observations"][2]["reasons"],
                         ["outside_window", "wrong_revision", "unexpected_replica"])

    def test_command(self):
        result = subprocess.run([sys.executable, str(DEMO.with_name("main.py")), str(DEMO)],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout), audit(self.doc))
