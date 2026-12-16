import json
import unittest
from pathlib import Path

from tools.swarm_ledger import ready, transition, validate


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(
            (Path(__file__).resolve().parent / "initial-ledger.json").read_text()
        )

    def test_initial(self):
        self.assertEqual(
            {t["id"] for t in ready(self.data)},
            {"bootstrap", "research", "platform", "security"},
        )

    def test_dependency_gate(self):
        with self.assertRaises(ValueError):
            transition(self.data, "coder", "claim", "worker")

    def test_complete_requires_evidence(self):
        transition(self.data, "bootstrap", "claim", "root")
        with self.assertRaises(ValueError):
            transition(self.data, "bootstrap", "complete", "root")

    def test_owner(self):
        transition(self.data, "bootstrap", "claim", "root")
        with self.assertRaises(ValueError):
            transition(self.data, "bootstrap", "complete", "other", ["test evidence"])

    def test_unlock(self):
        transition(self.data, "bootstrap", "claim", "root")
        transition(self.data, "bootstrap", "complete", "root", ["test evidence"])
        self.assertEqual(
            {x["id"] for x in ready(self.data)}, {"research", "platform", "security"}
        )

    def test_recovery(self):
        transition(self.data, "bootstrap", "claim", "root")
        transition(self.data, "bootstrap", "block", "root", reason="test blocker")
        self.assertEqual(
            {t["id"] for t in ready(self.data)}, {"research", "platform", "security"}
        )
        transition(self.data, "bootstrap", "requeue", reason="test changed condition")
        self.assertEqual(ready(self.data)[0]["id"], "bootstrap")

    def test_cycle(self):
        self.data["tasks"][0]["depends_on"] = ["release-coder"]
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_unknown_dependency(self):
        self.data["tasks"][0]["depends_on"] = ["missing"]
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_heartbeat(self):
        transition(self.data, "bootstrap", "claim", "root")
        self.assertIn(
            "heartbeat_at", transition(self.data, "bootstrap", "heartbeat", "root")
        )


if __name__ == "__main__":
    unittest.main()
