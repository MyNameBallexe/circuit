# ============================================================
#  logger.py  —  บันทึก scan ไปยัง Web Dashboard
#  อยู่ใน root folder เดียวกับ main.py
# ============================================================

import threading
import requests

WEB_ENDPOINT = "http://localhost:5050/api/add"


def _post(record: dict):
    try:
        requests.post(WEB_ENDPOINT, json=record, timeout=1)
    except Exception:
        pass  # web server ดับอยู่ก็ข้ามไป


def log_scan(barcode: str, product_name: str = "Unknown", lane_label: str = "-"):
    """
    เรียกทุกครั้งที่สแกนบาร์โค้ดสำเร็จ
    ส่งข้อมูลไป Flask ใน background thread (ไม่บล็อก main loop)

    ตัวอย่าง:
        from logger import log_scan
        log_scan("Ballkung", "Ballkung", "ซ้าย")
    """
    record = {
        "barcode":      barcode,
        "product_name": product_name,
        "lane_label":   lane_label,
    }
    threading.Thread(target=_post, args=(record,), daemon=True).start()