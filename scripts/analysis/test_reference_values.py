"""Synthetic checks for reference selection and Stage 2 CSV compatibility."""

import csv
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import reference_values as reference
from audit.recompute_table23 import DISPLAY, tuned_cells


DATASET = "openml__fixture__10"
MODEL = "rtdl_FTTransformer"
FIELDS = sorted(reference.REQUIRED_COLUMNS)


def trial(fold, source, accuracy_val, accuracy_test, loss_val, loss_test):
    return {
        "target_type": "binary", "dataset_name": DATASET,
        "dataset_fold_id": f"{DATASET}__fold_{fold}", "alg_name": MODEL,
        "hparam_source": source, "Accuracy__val": accuracy_val, "Accuracy__test": accuracy_test,
        "Log Loss__val": loss_val, "Log Loss__test": loss_test,
    }


class TestReferenceValues(unittest.TestCase):
    def test_csv_agrees_with_stage2_and_keeps_original_ties(self):
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "fixture.csv"
            with path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=FIELDS)
                writer.writeheader()
                for fold in range(10):
                    writer.writerows([
                        trial(fold, "random_2_s0", 0.9, 0.8, 0.6, 0.65),
                        trial(fold, "default", 0.9, 0.1, 0.2, 0.35),
                        trial(fold, "random_1_s0", 0.8, 0.95, 0.2, 0.95),
                        trial(fold, "missing", "", 1.0, "", 0.0),
                    ])
            pairs = [(10, MODEL)]
            actual = reference.selected_trials(path, pairs)
            stage2, _ = tuned_cells(path)
            for fold in range(10):
                key = (10, MODEL, fold)
                self.assertEqual(actual["accuracy"][key]["hparam_source"], "random_2_s0")
                self.assertEqual(actual["log_loss"][key]["hparam_source"], "default")
                self.assertEqual(
                    actual["log_loss"][key]["test"],
                    stage2[DISPLAY[MODEL], DATASET, f"{DATASET}__fold_{fold}"],
                )
                self.assertEqual(actual["accuracy"][key]["csv_record"], 4 * fold + 1)
            cell, = reference.summarize_cells(pairs, actual)
            self.assertEqual(cell["accuracy"]["reference_mean"], 0.8)
            self.assertEqual(cell["log_loss"]["reference_mean"], 0.35)

    def test_missing_fold_does_not_produce_a_ten_fold_average(self):
        pairs = [(10, MODEL)]
        winners = {
            "accuracy": {(10, MODEL, 0): {"validation": math.inf, "test": 0.7}},
            "log_loss": {},
        }
        cell, = reference.summarize_cells(pairs, winners)
        self.assertIsNone(cell["accuracy"]["reference_mean"])
        self.assertIsNone(cell["accuracy"]["folds"][0]["selected"]["validation"])
        self.assertEqual(cell["accuracy"]["valid_test_folds"], 1)
        self.assertIsNone(cell["log_loss"]["folds"][-1]["selected"])

    def test_rule_must_be_committed_and_match_the_worktree(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            rule = root / reference.RULE
            rule.parent.mkdir()
            adopted = b"Status: **adopted by the author.**\n"
            rule.write_bytes(adopted)
            with patch.object(reference.subprocess, "check_output", return_value=adopted):
                self.assertEqual(len(reference.committed_rule_sha256(root)), 64)
                rule.write_text("Status: **proposed.**\n")
                with self.assertRaisesRegex(ValueError, "differs"):
                    reference.committed_rule_sha256(root)
            with patch.object(reference.subprocess, "check_output", return_value=rule.read_bytes()):
                with self.assertRaisesRegex(ValueError, "proposed"):
                    reference.committed_rule_sha256(root)


if __name__ == "__main__":
    unittest.main()
