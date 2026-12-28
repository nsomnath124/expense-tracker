import csv
import os
import tempfile
import unittest

import tracker


class TestExpenseTracker(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_file = os.path.join(self.temp_dir.name, "test_expenses.json")
        self.csv_file = os.path.join(self.temp_dir.name, "test_report.csv")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_add_and_load_expense(self):
        entry = tracker.add_expense(12.50, "Food", "Lunch", filepath=self.data_file)
        self.assertEqual(entry["id"], 1)
        self.assertEqual(entry["amount"], 12.50)
        self.assertEqual(entry["category"], "food")
        self.assertEqual(entry["note"], "Lunch")

        loaded = tracker.load_expenses(self.data_file)
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0]["note"], "Lunch")

    def test_edit_expense(self):
        tracker.add_expense(10.00, "food", "Coffee", filepath=self.data_file)
        updated = tracker.edit_expense(1, amount=14.75, note="Coffee & muffin", filepath=self.data_file)
        self.assertIsNotNone(updated)
        self.assertEqual(updated["amount"], 14.75)
        self.assertEqual(updated["category"], "food")
        self.assertEqual(updated["note"], "Coffee & muffin")

        missing = tracker.edit_expense(99, amount=5.00, filepath=self.data_file)
        self.assertIsNone(missing)

    def test_delete_expense(self):
        tracker.add_expense(8.00, "transport", "Subway", filepath=self.data_file)
        tracker.add_expense(12.00, "food", "Salad", filepath=self.data_file)

        self.assertTrue(tracker.delete_expense(1, filepath=self.data_file))
        self.assertFalse(tracker.delete_expense(1, filepath=self.data_file))

        remaining = tracker.load_expenses(self.data_file)
        self.assertEqual(len(remaining), 1)
        self.assertEqual(remaining[0]["id"], 2)

        # Next ID should be 3, not a duplicate of 2
        third = tracker.add_expense(5.00, "other", "Pen", filepath=self.data_file)
        self.assertEqual(third["id"], 3)

    def test_get_summary(self):
        tracker.add_expense(10.00, "food", "Coffee & snack", filepath=self.data_file)
        tracker.add_expense(15.25, "Food", "Dinner", filepath=self.data_file)
        tracker.add_expense(5.50, "transport", "Bus", filepath=self.data_file)

        totals, grand_total = tracker.get_summary(self.data_file)
        self.assertEqual(totals["food"], 25.25)
        self.assertEqual(totals["transport"], 5.50)
        self.assertEqual(grand_total, 30.75)

    def test_export_csv(self):
        tracker.add_expense(20.00, "bills", "Internet", filepath=self.data_file)
        out_path = tracker.export_csv(csv_path=self.csv_file, filepath=self.data_file)

        self.assertTrue(os.path.exists(out_path))
        with open(out_path, "r") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["category"], "bills")
        self.assertEqual(rows[0]["amount"], "20.0")


if __name__ == "__main__":
    unittest.main()
