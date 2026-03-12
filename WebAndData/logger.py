# ============================================================
#  logger.py  —  บันทึกผลการแสกนลง Excel และแจ้ง Web Dashboard
# ============================================================

import os
import threading
import requests
import openpyxl
from openpyxl.styles import PatternFill, Alignment
from datetime import datetime

# ---- ตั้งค่า ----
DB_FILE      = "inventory.xlsx"
WEB_ENDPOINT = "http://localhost:5050/api/add"
HEADERS_ROW  = ["timestamp", "barcode", "product_name", "category", "quantity", "lane"]
_lock        = threading.Lock()


def _init_excel():
    if os.path.exists(DB_FILE):
        return
    from openpyxl.styles import Font
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Records"
    ws.append(HEADERS_ROW)
    for cell in ws[1]:
        cell.font      = Font(bold=True, color="FFFFFF")
        cell.fill      = PatternFill("solid", start_color="1A2B4A")
        cell.alignment = Alignment(horizontal="center")
    for col, width in zip("ABCDEF", [22, 18, 25, 15, 10, 10]):
        ws.column_dimensions[col].width = width
    wb.save(DB_FILE)


def _write_excel(record: dict):
    with _lock:
        wb = openpyxl.load_workbook(DB_FILE)
        ws = wb["Records"]
        row = [
            record["timestamp"],
            record["barcode"],
            record.get("product_name", "Unknown"),
            record.get("category", "-"),
            record.get("quantity", 1),
            record.get("lane", "-"),
        ]
        ws.append(row)
        last_row   = ws.max_row
        fill_color = "F0F4FF" if last_row % 2 == 0 else "FFFFFF"
        for cell in ws[last_row]:
            cell.fill      = PatternFill("solid", start_color=fill_color)
            cell.alignment = Alignment(horizontal="center")
        wb.save(DB_FILE)


def _notify_web(record: dict):
    try:
        requests.post(WEB_ENDPOINT, json=record, timeout=1)
    except Exception:
        pass


def log_scan(
    barcode:      str,
    product_name: str = "Unknown",
    category:     str = "-",
    quantity:     int = 1,
    lane:         str = "-",
    lane_label:   str = None,
):
    record = {
        "timestamp":    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "barcode":      barcode,
        "product_name": product_name,
        "category":     category,
        "quantity":     quantity,
        "lane":         lane_label if lane_label else lane,
    }
    threading.Thread(target=_write_excel, args=(record,), daemon=True).start()
    threading.Thread(target=_notify_web,  args=(record,), daemon=True).start()


_init_excel()