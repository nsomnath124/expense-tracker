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
    entry = {
        "id": len(expenses) + 1,
        "date": str(date.today()),
        "amount": round(float(amount), 2),
        "category": category.strip().lower(),
        "note": note.strip(),
    }
    expenses.append(entry)
    save_expenses(expenses, filepath)
    return entry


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
    print("Commands: add | list | summary | export | quit")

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
            print("Unknown command. Try: add, list, summary, export, or quit.")


if __name__ == "__main__":
    main()
