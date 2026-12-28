import csv
import os
import tempfile
import unittest

import tracker


class TestExpenseTracker(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.data_file = os.path.join(self.temp_dir.name, "test_expenses.json")
        self.budget_file = os.path.join(self.temp_dir.name, "test_budget.json")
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

    def test_edit_expense(self):
        tracker.add_expense(10.00, "food", "Coffee", filepath=self.data_file)
        updated = tracker.edit_expense(1, amount=14.75, note="Coffee & muffin", filepath=self.data_file)
        self.assertIsNotNone(updated)
        self.assertEqual(updated["amount"], 14.75)
        self.assertEqual(updated["note"], "Coffee & muffin")
        self.assertIsNone(tracker.edit_expense(99, amount=5.00, filepath=self.data_file))

    def test_delete_expense(self):
        tracker.add_expense(8.00, "transport", "Subway", filepath=self.data_file)
        tracker.add_expense(12.00, "food", "Salad", filepath=self.data_file)

        self.assertTrue(tracker.delete_expense(1, filepath=self.data_file))
        self.assertFalse(tracker.delete_expense(1, filepath=self.data_file))

        third = tracker.add_expense(5.00, "other", "Pen", filepath=self.data_file)
        self.assertEqual(third["id"], 3)

    def test_get_summary(self):
        tracker.add_expense(10.00, "food", "Coffee & snack", filepath=self.data_file)
        tracker.add_expense(15.25, "Food", "Dinner", filepath=self.data_file)
        tracker.add_expense(5.50, "transport", "Bus", filepath=self.data_file)

        totals, grand_total = tracker.get_summary(filepath=self.data_file)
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

    def test_filter_expenses(self):
        tracker.add_expense(10.00, "food", "Pizza", expense_date="2026-11-05", filepath=self.data_file)
        tracker.add_expense(20.00, "food", "Sushi", expense_date="2026-12-10", filepath=self.data_file)
        tracker.add_expense(30.00, "bills", "Electric", expense_date="2026-12-15", filepath=self.data_file)

        dec_food = tracker.filter_expenses(category="food", month="2026-12", filepath=self.data_file)
        self.assertEqual(len(dec_food), 1)
        self.assertEqual(dec_food[0]["note"], "Sushi")

        kw = tracker.filter_expenses(keyword="elec", filepath=self.data_file)
        self.assertEqual(len(kw), 1)

    def test_budget_status_levels(self):
        status = tracker.get_budget_status(month="2026-12", filepath=self.data_file, budget_filepath=self.budget_file)
        self.assertEqual(status["status"], "unset")

        tracker.set_budget(100.00, filepath=self.budget_file)
        tracker.add_expense(50.00, "food", "Groceries", expense_date="2026-12-01", filepath=self.data_file)
        ok_status = tracker.get_budget_status(month="2026-12", filepath=self.data_file, budget_filepath=self.budget_file)
        self.assertEqual(ok_status["status"], "ok")
        self.assertEqual(ok_status["top_category"], "food")

        tracker.add_expense(35.00, "bills", "Phone", expense_date="2026-12-05", filepath=self.data_file)
        warn_status = tracker.get_budget_status(month="2026-12", filepath=self.data_file, budget_filepath=self.budget_file)
        self.assertEqual(warn_status["status"], "warning")

        tracker.add_expense(25.00, "food", "Dinner", expense_date="2026-12-10", filepath=self.data_file)
        over_status = tracker.get_budget_status(month="2026-12", filepath=self.data_file, budget_filepath=self.budget_file)
        self.assertEqual(over_status["status"], "exceeded")
        self.assertEqual(over_status["remaining"], -10.0)


if __name__ == "__main__":
    unittest.main()
