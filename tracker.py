import csv
import json
import os
from datetime import date

DATA_FILE = "expenses.json"
BUDGET_FILE = "budget.json"


def load_expenses(filepath=DATA_FILE):
    if not os.path.exists(filepath):
        return []
    with open(filepath, "r") as f:
        return json.load(f)


def save_expenses(expenses, filepath=DATA_FILE):
    with open(filepath, "w") as f:
        json.dump(expenses, f, indent=2)


def set_budget(monthly_limit, filepath=BUDGET_FILE):
    limit = round(float(monthly_limit), 2)
    if limit <= 0:
        raise ValueError("Budget limit must be greater than 0.")
    data = {"monthly_limit": limit}
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)
    return limit


def get_budget(filepath=BUDGET_FILE):
    if not os.path.exists(filepath):
        return None
    with open(filepath, "r") as f:
        return json.load(f).get("monthly_limit")


def add_expense(amount, category, note="", expense_date=None, filepath=DATA_FILE):
    expenses = load_expenses(filepath)
    next_id = max((e["id"] for e in expenses), default=0) + 1
    entry = {
        "id": next_id,
        "date": str(expense_date or date.today()),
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


def filter_expenses(category=None, month=None, keyword=None, filepath=DATA_FILE):
    expenses = load_expenses(filepath)
    results = []
    cat_q = category.strip().lower() if category else None
    kw_q = keyword.strip().lower() if keyword else None

    for item in expenses:
        if cat_q and item["category"] != cat_q:
            continue
        if month and not item["date"].startswith(month):
            continue
        if kw_q and kw_q not in item["note"].lower() and kw_q not in item["category"]:
            continue
        results.append(item)
    return results


def get_summary(month=None, filepath=DATA_FILE):
    expenses = filter_expenses(month=month, filepath=filepath)
    totals = {}
    grand_total = 0.0
    for item in expenses:
        cat = item["category"]
        totals[cat] = round(totals.get(cat, 0.0) + item["amount"], 2)
        grand_total = round(grand_total + item["amount"], 2)
    return totals, grand_total


def get_budget_status(month=None, filepath=DATA_FILE, budget_filepath=BUDGET_FILE):
    target_month = month or str(date.today())[:7]
    limit = get_budget(budget_filepath)
    totals, spent = get_summary(month=target_month, filepath=filepath)

    top_category = max(totals.items(), key=lambda x: x[1])[0] if totals else None
    top_amount = totals.get(top_category, 0.0) if top_category else 0.0

    if limit is None:
        return {
            "month": target_month,
            "limit": None,
            "spent": spent,
            "remaining": None,
            "percent": 0.0,
            "status": "unset",
            "message": f"No monthly budget set yet. Spent ${spent:.2f} in {target_month}.",
            "top_category": top_category,
            "top_amount": top_amount,
        }

    remaining = round(limit - spent, 2)
    percent = round((spent / limit) * 100, 1)

    if spent > limit:
        status = "exceeded"
        message = f"ALERT: Over budget for {target_month}! Spent ${spent:.2f} of ${limit:.2f} (${abs(remaining):.2f} over)."
    elif percent >= 80:
        status = "warning"
        message = f"WARNING: {percent}% of your {target_month} budget used (${remaining:.2f} left)."
    else:
        status = "ok"
        message = f"On track for {target_month}: {percent}% used (${remaining:.2f} remaining)."

    return {
        "month": target_month,
        "limit": limit,
        "spent": spent,
        "remaining": remaining,
        "percent": percent,
        "status": status,
        "message": message,
        "top_category": top_category,
        "top_amount": top_amount,
    }


def export_csv(csv_path="expenses_report.csv", filepath=DATA_FILE):
    expenses = load_expenses(filepath)
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "date", "amount", "category", "note"])
        writer.writeheader()
        writer.writerows(expenses)
    return csv_path


def main():
    print("=== Expense Tracker v1.3.0 ===")
    print("Commands: add | list | search | edit | delete | summary | budget | export | quit")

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
                info = get_budget_status()
                if info["status"] in ("warning", "exceeded"):
                    print(info["message"])
            except ValueError:
                print("Please enter a valid number for the amount.")
        elif cmd == "list":
            expenses = load_expenses()
            if not expenses:
                print("No expenses recorded yet.")
            for e in expenses:
                print(f"#{e['id']} | {e['date']} | ${e['amount']:.2f} | {e['category']} | {e['note']}")
        elif cmd == "search":
            kw = input("Keyword (or Enter to skip): ").strip() or None
            cat = input("Category (or Enter to skip): ").strip() or None
            month = input("Month YYYY-MM (or Enter to skip): ").strip() or None
            matches = filter_expenses(category=cat, month=month, keyword=kw)
            if not matches:
                print("No matching expenses found.")
            for e in matches:
                print(f"#{e['id']} | {e['date']} | ${e['amount']:.2f} | {e['category']} | {e['note']}")
        elif cmd == "budget":
            raw = input("Enter monthly budget ($) or press Enter to view status: ").strip()
            if raw:
                try:
                    limit = set_budget(float(raw))
                    print(f"Monthly budget set to ${limit:.2f}.")
                except ValueError as err:
                    print(f"Invalid budget: {err}")
            info = get_budget_status()
            print(info["message"])
            if info["top_category"]:
                print(f"Top category ({info['month']}): {info['top_category'].capitalize()} (${info['top_amount']:.2f})")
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
            print("Unknown command. Try: add, list, search, edit, delete, summary, budget, export, or quit.")


if __name__ == "__main__":
    main()
