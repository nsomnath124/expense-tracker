import html
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import tracker

HOST = "127.0.0.1"
PORT = 8000


def render_page(message=""):
    expenses = tracker.load_expenses()
    totals, grand_total = tracker.get_summary()

    summary_items = "".join(
        f'<div class="summary-pill"><span>{html.escape(cat.capitalize())}</span><strong>${amt:.2f}</strong></div>'
        for cat, amt in sorted(totals.items())
    ) or '<p class="muted">No expenses yet.</p>'

    rows = ""
    for e in reversed(expenses):
        eid = e["id"]
        amt = f'{e["amount"]:.2f}'
        cat = html.escape(e["category"])
        note = html.escape(e["note"])
        dt = html.escape(e["date"])
        rows += f"""
        <tr>
            <td>#{eid}</td>
            <td>{dt}</td>
            <td>
                <form method="POST" action="/edit" class="inline-form">
                    <input type="hidden" name="id" value="{eid}">
                    <input type="number" step="0.01" name="amount" value="{amt}" required class="num-input">
                    <input type="text" name="category" value="{cat}" required class="cat-input">
                    <input type="text" name="note" value="{note}" placeholder="Note" class="note-input">
                    <button type="submit" class="btn btn-small">Save</button>
                </form>
            </td>
            <td class="actions-cell">
                <form method="POST" action="/delete" style="display:inline;">
                    <input type="hidden" name="id" value="{eid}">
                    <button type="submit" class="btn btn-small btn-danger">Delete</button>
                </form>
            </td>
        </tr>
        """

    if not rows:
        rows = '<tr><td colspan="4" class="empty">No expenses recorded yet. Add your first one above!</td></tr>'

    alert_html = f'<div class="alert">{html.escape(message)}</div>' if message else ""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Expense Tracker</title>
    <style>
        * {{ box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
        body {{ margin: 0; padding: 24px; background: #f4f6f9; color: #1f2937; }}
        .container {{ max-width: 920px; margin: 0 auto; }}
        header {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }}
        h1 {{ margin: 0; font-size: 1.75rem; }}
        .card {{ background: #fff; border-radius: 10px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); }}
        .alert {{ background: #dcfce7; color: #166534; padding: 10px 14px; border-radius: 8px; margin-bottom: 16px; font-weight: 500; }}
        .add-form {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }}
        input {{ padding: 8px 10px; border: 1px solid #d1d5db; border-radius: 6px; font-size: 0.95rem; }}
        .num-input {{ width: 95px; }}
        .cat-input {{ width: 130px; }}
        .note-input {{ flex: 1; min-width: 140px; }}
        .btn {{ background: #2563eb; color: #fff; border: none; border-radius: 6px; padding: 9px 16px; cursor: pointer; font-weight: 600; text-decoration: none; font-size: 0.9rem; }}
        .btn:hover {{ background: #1d4ed8; }}
        .btn-secondary {{ background: #4b5563; }}
        .btn-secondary:hover {{ background: #374151; }}
        .btn-small {{ padding: 6px 10px; font-size: 0.85rem; }}
        .btn-danger {{ background: #dc2626; }}
        .btn-danger:hover {{ background: #b91c1c; }}
        .summary-grid {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-top: 10px; }}
        .summary-pill {{ background: #eff6ff; color: #1e40af; padding: 8px 14px; border-radius: 8px; display: flex; gap: 10px; align-items: center; }}
        .grand-total {{ font-size: 1.25rem; font-weight: 700; color: #111827; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
        th, td {{ text-align: left; padding: 10px 8px; border-bottom: 1px solid #e5e7eb; vertical-align: middle; }}
        th {{ font-size: 0.85rem; text-transform: uppercase; color: #6b7280; }}
        .inline-form {{ display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }}
        .actions-cell {{ white-space: nowrap; }}
        .empty, .muted {{ color: #6b7280; text-align: center; padding: 16px; }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>Expense Tracker</h1>
            <a href="/export" class="btn btn-secondary">Export CSV</a>
        </header>

        {alert_html}

        <div class="card">
            <h2 style="margin-top:0; font-size:1.1rem;">Add Expense</h2>
            <form method="POST" action="/add" class="add-form">
                <input type="number" step="0.01" name="amount" placeholder="Amount ($)" required class="num-input">
                <input type="text" name="category" placeholder="Category (food, bills...)" required class="cat-input">
                <input type="text" name="note" placeholder="Note (optional)" class="note-input">
                <button type="submit" class="btn">Add</button>
            </form>
        </div>

        <div class="card">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <h2 style="margin:0; font-size:1.1rem;">Summary</h2>
                <span class="grand-total">Total: ${grand_total:.2f}</span>
            </div>
            <div class="summary-grid">{summary_items}</div>
        </div>

        <div class="card">
            <h2 style="margin-top:0; font-size:1.1rem;">Expenses</h2>
            <table>
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Date</th>
                        <th>Amount / Category / Note (Editable)</th>
                        <th>Action</th>
                    </tr>
                </thead>
                <tbody>
                    {rows}
                </tbody>
            </table>
        </div>
    </div>
</body>
</html>"""


class ExpenseHandler(BaseHTTPRequestHandler):
    def _send_html(self, body, status=200):
        encoded = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _redirect(self, location="/"):
        self.send_response(303)
        self.send_header("Location", location)
        self.end_headers()

    def _read_form(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length).decode("utf-8")
        return parse_qs(raw)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            params = parse_qs(parsed.query)
            msg = params.get("msg", [""])[0]
            self._send_html(render_page(msg))
        elif parsed.path == "/export":
            csv_path = tracker.export_csv()
            with open(csv_path, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="expenses_report.csv"')
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self._send_html("<h1>404 Not Found</h1>", status=404)

    def do_POST(self):
        form = self._read_form()
        if self.path == "/add":
            try:
                amount = float(form.get("amount", ["0"])[0])
                category = form.get("category", ["other"])[0]
                note = form.get("note", [""])[0]
                entry = tracker.add_expense(amount, category, note)
                self._redirect(f"/?msg=Added+expense+%23{entry['id']}")
            except ValueError:
                self._redirect("/?msg=Invalid+amount")
        elif self.path == "/edit":
            try:
                expense_id = int(form.get("id", ["0"])[0])
                amount = float(form.get("amount", ["0"])[0])
                category = form.get("category", [""])[0]
                note = form.get("note", [""])[0]
                updated = tracker.edit_expense(expense_id, amount=amount, category=category, note=note)
                if updated:
                    self._redirect(f"/?msg=Updated+expense+%23{expense_id}")
                else:
                    self._redirect(f"/?msg=Expense+%23{expense_id}+not+found")
            except ValueError:
                self._redirect("/?msg=Invalid+input")
        elif self.path == "/delete":
            try:
                expense_id = int(form.get("id", ["0"])[0])
                if tracker.delete_expense(expense_id):
                    self._redirect(f"/?msg=Deleted+expense+%23{expense_id}")
                else:
                    self._redirect(f"/?msg=Expense+%23{expense_id}+not+found")
            except ValueError:
                self._redirect("/?msg=Invalid+ID")
        else:
            self._send_html("<h1>404 Not Found</h1>", status=404)

    def log_message(self, format, *args):
        return


def run():
    server = HTTPServer((HOST, PORT), ExpenseHandler)
    print(f"Expense Tracker Web UI running at http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        server.server_close()


if __name__ == "__main__":
    run()
