# ============================================================
#  barcode_reader.py  —  decode บาร์โค้ดจากภาพ
# ============================================================

import cv2
import numpy as np
from pyzbar import pyzbar
from dataclasses import dataclass


@dataclass
class BarcodeResult:
    data:  str
    btype: str
    x:     int
    y:     int
    w:     int
    h:     int


def _variants(gray: np.ndarray):
    """
    คืน list ของ (img, inv_scale)
    เรียงจากเร็ว/เบาไปหนัก — หยุดทันทีที่เจอ
    """
    # 1. ต้นฉบับ
    yield gray, 1.0

    # 2. downscale 0.5x (barcode ใหญ่/ใกล้)
    d = cv2.resize(gray, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    yield d, 2.0

    # 3. upscale 2x (barcode เล็ก/ไกล)
    u = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
    yield u, 0.5

    # 4. sharpen — ช่วยกล้องคม/contrast ต่ำ
    k     = np.array([[0,-1,0],[-1,5,-1],[0,-1,0]], dtype=np.float32)
    sharp = cv2.filter2D(gray, -1, k)
    yield sharp, 1.0

    # 5. sharpen + upscale
    yield cv2.filter2D(u, -1, k), 0.5

    # 6. adaptive threshold — แยกเส้นได้ดีแม้แสงไม่สม่ำเสมอ
    th = cv2.adaptiveThreshold(
        gray, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY, 15, 4
    )
    yield th, 1.0

    # 7. adaptive threshold + upscale
    th_u = cv2.adaptiveThreshold(
        u, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY, 15, 4
    )
    yield th_u, 0.5

    # 8. CLAHE + upscale — กล้องมืด/contrast ต่ำ
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    cl    = clahe.apply(u)
    yield cl, 0.5

    # 9. CLAHE + threshold + upscale
    cl_th = cv2.adaptiveThreshold(
        cl, 255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY, 15, 4
    )
    yield cl_th, 0.5


def _parse(decoded, inv_scale, roi_x, roi_y, seen):
    results = []
    for bc in decoded:
        data = bc.data.decode("utf-8", errors="ignore").strip()
        if not data or data in seen:
            continue
        seen.add(data)
        results.append(BarcodeResult(
            data  = data,
            btype = bc.type,
            x     = int(bc.rect.left   * inv_scale) + roi_x,
            y     = int(bc.rect.top    * inv_scale) + roi_y,
            w     = int(bc.rect.width  * inv_scale),
            h     = int(bc.rect.height * inv_scale),
        ))
    return results


def decode(frame, roi_x=0, roi_y=0, roi_w=None, roi_h=None) -> list[BarcodeResult]:
    h_full, w_full = frame.shape[:2]
    roi_w = roi_w or w_full
    roi_h = roi_h or h_full

    roi  = frame[roi_y:roi_y+roi_h, roi_x:roi_x+roi_w]
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)

    seen = set()

    # ลอง ROI ก่อน
    for img, inv_scale in _variants(gray):
        decoded = pyzbar.decode(img)
        results = _parse(decoded, inv_scale, roi_x, roi_y, seen)
        if results:
            return results

    # fallback: ลอง full frame (barcode อาจหลุด ROI)
    gray_full = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    for img, inv_scale in _variants(gray_full):
        decoded = pyzbar.decode(img)
        results = _parse(decoded, inv_scale, 0, 0, seen)
        if results:
            return results


    return []