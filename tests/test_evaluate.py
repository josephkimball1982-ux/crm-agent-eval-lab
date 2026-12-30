import csv
import json
from pathlib import Path
import unittest

from evaluate import action, score, select_checkpoint

ROOT = Path(__file__).resolve().parents[1]


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads((ROOT / "data/cases.json").read_text(encoding="utf-8"))
        self.pred = json.loads((ROOT / "data/mock_predictions.json").read_text(encoding="utf-8"))
        with (ROOT / "data/checkpoints.csv").open(newline="", encoding="utf-8") as source:
            self.rows = [{k: int(v) for k, v in row.items()} for row in csv.DictReader(source)]

    def test_demo_counts(self):
        result = score(self.cases, self.pred)
        self.assertEqual((result["n"], result["correct"], result["valid_reads"]), (16, 11, 5))
        self.assertEqual((result["false_lookups"], result["wrong_object"], result["needless_holds"]), (2, 2, 1))

    def test_duplicate_id(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            score(self.cases, self.pred + [self.pred[0]])

    def test_missing_prediction(self):
        with self.assertRaisesRegex(ValueError, "complete case panel"):
            score(self.cases, self.pred[:-1])

    def test_wrong_entity_action_schema(self):
        with self.assertRaises(ValueError):
            action({"action": "READ_TASK", "target": "L-100"})

    def test_hold_does_not_accept_target(self):
        with self.assertRaises(ValueError):
            action({"action": "HOLD", "target": "L-100"})

    def test_extra_action_fields_rejected(self):
        with self.assertRaises(ValueError):
            action({"action": "REFUSE", "target": None, "execute": True})

    def test_select_archived_checkpoint(self):
        chosen = select_checkpoint(self.rows)
        self.assertEqual(chosen["step"], 19619)
        self.assertEqual(chosen["false_lookups"] + chosen["wrong_object"], 28)

    def test_selector_independent_of_order(self):
        self.assertEqual(select_checkpoint(list(reversed(self.rows)))["step"], 19619)

    def test_malformed_counts(self):
        altered = [dict(r) for r in self.rows]
        altered[0]["false_lookups"] = 901
        with self.assertRaises(ValueError):
            select_checkpoint(altered)

    def test_mismatched_panel(self):
        altered = [dict(r) for r in self.rows]
        altered[0]["n"] += 1
        with self.assertRaises(ValueError):
            select_checkpoint(altered)


if __name__ == "__main__":
    unittest.main()
