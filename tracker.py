import csv
import json
import os
from datetime import date

DATA_FILE = "expenses.json"


def load_expenses(filepath=DATA_FILE):
    if not os.path.exists(filepath):
        return []
    with open(filepath, "r") as f:
        return json.load(f)


def save_expenses(expenses, filepath=DATA_FILE):
    with open(filepath, "w") as f:
        json.dump(expenses, f, indent=2)


def add_expense(amount, category, note="", filepath=DATA_FILE):
    expenses = load_expenses(filepath)
    next_id = max((e["id"] for e in expenses), default=0) + 1
    entry = {
        "id": next_id,
        "date": str(date.today()),
        "amount": round(float(amount), 2),
        "category": category.strip().lower(),
        "note": note.strip(),
    }
    expenses.append(entry)
    save_expenses(expenses, filepath)
    return entry


def delete_expense(expense_id, filepath=DATA_FILE):
    expenses = load_expenses(filepath)
    updated = [e for e in expenses if e["id"] != expense_id]
    if len(updated) == len(expenses):
        return False
    save_expenses(updated, filepath)
    return True


def edit_expense(expense_id, amount=None, category=None, note=None, filepath=DATA_FILE):
    expenses = load_expenses(filepath)
    for item in expenses:
        if item["id"] == expense_id:
            if amount is not None:
                item["amount"] = round(float(amount), 2)
            if category is not None and category.strip():
                item["category"] = category.strip().lower()
            if note is not None:
                item["note"] = note.strip()
            save_expenses(expenses, filepath)
            return item
    return None


def get_summary(filepath=DATA_FILE):
    expenses = load_expenses(filepath)
    totals = {}
    grand_total = 0.0
    for item in expenses:
        cat = item["category"]
        totals[cat] = round(totals.get(cat, 0.0) + item["amount"], 2)
        grand_total = round(grand_total + item["amount"], 2)
    return totals, grand_total


def export_csv(csv_path="expenses_report.csv", filepath=DATA_FILE):
    expenses = load_expenses(filepath)
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "date", "amount", "category", "note"])
        writer.writeheader()
        writer.writerows(expenses)
    return csv_path


def main():
    print("=== Expense Tracker ===")
    print("Commands: add | list | edit | delete | summary | export | quit")

    while True:
        cmd = input("\n> ").strip().lower()

        if cmd == "quit":
            print("Goodbye!")
            break
        elif cmd == "add":
            try:
                amount = float(input("Amount: $"))
                category = input("Category (food/transport/bills/other): ")
                note = input("Note (optional): ")
                entry = add_expense(amount, category, note)
                print(f"Saved #{entry['id']}: ${entry['amount']:.2f} ({entry['category']})")
            except ValueError:
                print("Please enter a valid number for the amount.")
        elif cmd == "list":
            expenses = load_expenses()
            if not expenses:
                print("No expenses recorded yet.")
            for e in expenses:
                print(f"#{e['id']} | {e['date']} | ${e['amount']:.2f} | {e['category']} | {e['note']}")
        elif cmd == "edit":
            try:
                expense_id = int(input("Expense ID to edit: "))
                raw_amount = input("New amount (press Enter to keep): ").strip()
                amount = float(raw_amount) if raw_amount else None
                category = input("New category (press Enter to keep): ").strip() or None
                raw_note = input("New note (press Enter to keep): ")
                note = raw_note if raw_note != "" else None
                updated = edit_expense(expense_id, amount=amount, category=category, note=note)
                if updated:
                    print(f"Updated #{updated['id']}: ${updated['amount']:.2f} ({updated['category']}) - {updated['note']}")
                else:
                    print(f"Expense #{expense_id} not found.")
            except ValueError:
                print("Please enter valid numbers for ID and amount.")
        elif cmd == "delete":
            try:
                expense_id = int(input("Expense ID to delete: "))
                if delete_expense(expense_id):
                    print(f"Deleted expense #{expense_id}.")
                else:
                    print(f"Expense #{expense_id} not found.")
            except ValueError:
                print("Please enter a valid numeric ID.")
        elif cmd == "summary":
            totals, grand_total = get_summary()
            if not totals:
                print("No expenses to summarize.")
            else:
                for cat, amt in totals.items():
                    print(f"  {cat.capitalize()}: ${amt:.2f}")
                print(f"Total: ${grand_total:.2f}")
        elif cmd == "export":
            path = export_csv()
            print(f"Exported report to {path}")
        else:
            print("Unknown command. Try: add, list, edit, delete, summary, export, or quit.")


if __name__ == "__main__":
    main()
