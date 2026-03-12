from flask import Flask, jsonify, request
from flask.templating import render_template_string
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from datetime import datetime
import os

app = Flask(__name__)
DB_FILE = "inventory.xlsx"

HEADERS = ["timestamp", "barcode", "product_name", "category", "quantity", "lane"]

def init_db():
    if not os.path.exists(DB_FILE):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Records"
        ws.append(HEADERS)
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", start_color="1A2B4A")
            cell.alignment = Alignment(horizontal="center")
        ws.column_dimensions["A"].width = 22
        ws.column_dimensions["B"].width = 18
        ws.column_dimensions["C"].width = 25
        ws.column_dimensions["D"].width = 15
        ws.column_dimensions["E"].width = 10
        ws.column_dimensions["F"].width = 10
        wb.save(DB_FILE)

def read_records():
    try:
        df = pd.read_excel(DB_FILE, sheet_name="Records", dtype={"barcode": str})
        if df.empty:
            return []
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        return df.to_dict("records")
    except Exception:
        return []

def write_record(data):
    wb = openpyxl.load_workbook(DB_FILE)
    ws = wb["Records"]
    row = [
        data["timestamp"],
        data["barcode"],
        data.get("product_name", "Unknown"),
        data.get("category", "-"),
        data.get("quantity", 1),
        data.get("lane", "-"),
    ]
    ws.append(row)
    last_row = ws.max_row
    fill_color = "F0F4FF" if last_row % 2 == 0 else "FFFFFF"
    for cell in ws[last_row]:
        cell.fill = PatternFill("solid", start_color=fill_color)
        cell.alignment = Alignment(horizontal="center")
    wb.save(DB_FILE)

@app.route("/")
def index():
    return render_template_string(open("templates/index.html").read())

@app.route("/api/records")
def get_records():
    records = read_records()
    result = []
    for r in records:
        ts = r["timestamp"]
        result.append({
            "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S") if hasattr(ts, "strftime") else str(ts),
            "barcode": str(r.get("barcode", "")),
            "product_name": r.get("product_name", ""),
            "category": r.get("category", ""),
            "quantity": int(r.get("quantity", 1)),
            "lane": str(r.get("lane", "")),
        })
    return jsonify(result)

@app.route("/api/add", methods=["POST"])
def add_record():
    data = request.json
    if not data.get("barcode"):
        return jsonify({"error": "barcode required"}), 400
    data["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    write_record(data)
    return jsonify({"success": True, "timestamp": data["timestamp"]})

@app.route("/api/daily_totals")
def daily_totals():
    records = read_records()
    if not records:
        return jsonify([])
    df = pd.DataFrame(records)
    df["date"] = df["timestamp"].dt.date
    totals = df.groupby("date").agg(
        total_items    =("quantity", "sum"),
        unique_products=("barcode",  "nunique"),
        scan_count     =("barcode",  "count"),
    ).reset_index()
    totals["date"] = totals["date"].astype(str)
    return jsonify(totals.to_dict("records"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5050)