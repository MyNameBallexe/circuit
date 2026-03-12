# ============================================================
#  main_burst_test.py  —  Burst Capture + Super-Resolution
#  ทดสอบเท่านั้น — ไม่กระทบ main.py
#
#  Flow:
#  ถ่าย 5 frames → detect ตำแหน่ง barcode ด้วย contour
#  → crop → upscale/sharpen → pyzbar decode
#  → ได้ค่า → cooldown (SCAN_COOLDOWN วิ) → วนใหม่
# ============================================================

import cv2
import time
import threading
import requests
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed
from pyzbar import pyzbar
from pyzbar.pyzbar import ZBarSymbol
import os

os.environ["ZBAR_DEBUG"] = "0"

import config
from camera      import CameraStream
from serial_comm import SerialComm
from logger      import log_scan

API_BASE = "http://localhost:5050"

# ── Product cache ──────────────────────────────────────────────────
_product_cache = {}
_cache_lock    = threading.Lock()

def _fetch_products():
    try:
        r = requests.get(f"{API_BASE}/api/products", timeout=2)
        new_cache = {p["barcode"]: p for p in r.json()}
        with _cache_lock:
            _product_cache.clear()
            _product_cache.update(new_cache)
        return True
    except Exception:
        return False

def _cache_worker():
    while True:
        _fetch_products()
        time.sleep(10)

def get_product(barcode):
    with _cache_lock:
        return _product_cache.get(barcode)

def classify(barcode):
    p = get_product(barcode)
    return p["esp32_command"] if p else config.UNKNOWN_COMMAND


# ── Barcode locator ────────────────────────────────────────────────
def locate_barcode_region(gray: np.ndarray):
    """
    ใช้ morphology หา region ที่น่าจะเป็นบาร์โค้ด
    คืน (x, y, w, h) หรือ None ถ้าหาไม่เจอ
    """
    # gradient แนวนอน - barcode มีเส้นแนวตั้งหนาแน่น
    grad_x = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    grad_y = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    grad   = cv2.subtract(cv2.convertScaleAbs(grad_x),
                          cv2.convertScaleAbs(grad_y))
    grad   = cv2.convertScaleAbs(grad)

    # blur + threshold รวม gradient เข้าหากัน
    blurred = cv2.blur(grad, (9, 9))
    _, thresh = cv2.threshold(blurred, 225, 255, cv2.THRESH_BINARY)

    # morphology ปิดช่องว่างระหว่างเส้น
    kernel  = cv2.getStructuringElement(cv2.MORPH_RECT, (21, 7))
    closed  = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
    eroded  = cv2.erode(closed,  None, iterations=4)
    dilated = cv2.dilate(eroded, None, iterations=4)

    contours, _ = cv2.findContours(dilated,
                                   cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None

    # เอก contour ที่ใหญ่ที่สุด
    c = max(contours, key=cv2.contourArea)
    if cv2.contourArea(c) < 500:   # เล็กเกินไป = noise
        return None

    x, y, w, h = cv2.boundingRect(c)
    # เพิ่ม padding รอบๆ
    pad = 20
    x = max(0, x - pad)
    y = max(0, y - pad)
    w = min(gray.shape[1] - x, w + pad * 2)
    h = min(gray.shape[0] - y, h + pad * 2)
    return x, y, w, h


# ── Super-res decode ───────────────────────────────────────────────
SYMBOLS = [ZBarSymbol.CODE128, ZBarSymbol.CODE39,
           ZBarSymbol.EAN13,   ZBarSymbol.EAN8,
           ZBarSymbol.QRCODE,  ZBarSymbol.UPCA]

def _super_decode(crop_gray: np.ndarray):
    """
    upscale + หลาย preprocessing → decode
    คืน string หรือ None
    """
    variants = []

    # 1. ต้นฉบับ
    variants.append(crop_gray)

    # 2. upscale 2x
    u2 = cv2.resize(crop_gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    variants.append(u2)

    # 3. upscale 3x
    u3 = cv2.resize(crop_gray, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
    variants.append(u3)

    # 4. sharpen + upscale
    k     = np.array([[0,-1,0],[-1,5,-1],[0,-1,0]], dtype=np.float32)
    sharp = cv2.filter2D(u2, -1, k)
    variants.append(sharp)

    # 5. CLAHE + upscale
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    variants.append(clahe.apply(u2))

    # 6. adaptive threshold + upscale
    variants.append(cv2.adaptiveThreshold(
        u2, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY, 15, 4))

    # 7. CLAHE + threshold + upscale 3x
    cl3 = clahe.apply(u3)
    variants.append(cv2.adaptiveThreshold(
        cl3, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY, 15, 4))

    for img in variants:
        results = pyzbar.decode(img, symbols=SYMBOLS)
        if results:
            data = results[0].data.decode("utf-8", errors="ignore").strip()
            if data:
                return data
    return None


def decode_burst(frames: list, roi_x, roi_y, roi_w, roi_h):
    """
    1. crop ROI จากทุก frame
    2. locate barcode region ด้วย contour
    3. crop เฉพาะบริเวณ barcode → super decode
    คืน (barcode_str, box) หรือ (None, None)
    """
    best_box = None

    def process_frame(frame):
        roi  = frame[roi_y:roi_y+roi_h, roi_x:roi_x+roi_w]
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)

        # locate barcode region
        box = locate_barcode_region(gray)
        if box:
            bx, by, bw, bh = box
            crop = gray[by:by+bh, bx:bx+bw]
        else:
            crop = gray   # fallback: ใช้ ROI ทั้งหมด

        result = _super_decode(crop)
        return result, box

    # decode 5 frames พร้อมกัน
    with ThreadPoolExecutor(max_workers=5) as ex:
        futures = {ex.submit(process_frame, f): f for f in frames}
        for fut in as_completed(futures):
            data, box = fut.result()
            if data:
                if box:
                    bx, by, bw, bh = box
                    best_box = (roi_x + bx, roi_y + by, bw, bh)
                return data, best_box

    return None, None


# ── UI ─────────────────────────────────────────────────────────────
def draw_ui(frame, state, last_cmd, last_bc, box, attempt):
    rx, ry, rw, rh = config.ROI_X, config.ROI_Y, config.ROI_W, config.ROI_H

    colors = {
        "SCANNING":  (0, 200, 255),
        "FOUND":     (0, 255, 100),
        "COOLDOWN":  (255, 150, 0),
    }
    color = colors.get(state, (100, 100, 100))

    # ROI
    cv2.rectangle(frame, (rx, ry), (rx+rw, ry+rh), color, 2)
    cv2.putText(frame, f"SCAN ZONE [{state}]", (rx, ry - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)

    # barcode box (ถ้า locate เจอ)
    if box:
        bx, by, bw, bh = box
        cv2.rectangle(frame, (bx, by), (bx+bw, by+bh), (0, 255, 0), 2)
        cv2.putText(frame, "BARCODE", (bx, by - 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 0), 1)

    # info
    cv2.putText(frame, f"CMD: {last_cmd}", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 200, 255), 2)
    if last_bc:
        cv2.putText(frame, f"BC:  {last_bc}", (10, 58),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 150), 1)
    cv2.putText(frame, f"attempt: {attempt}", (10, 82),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (150, 150, 200), 1)
    cv2.putText(frame, "Q = quit", (10, frame.shape[0] - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.4, (150, 150, 150), 1)


# ── Main ───────────────────────────────────────────────────────────
BURST_SIZE    = 5      # จำนวน frames ต่อ burst
BURST_DELAY   = 0.0    # หน่วงระหว่าง frame ใน burst (วิ) — 0 = เร็วสุด

def main():
    print("=" * 50)
    print("  Burst Super-Resolution Test")
    print("=" * 50)

    print("[init] เชื่อมต่อ Flask...")
    for _ in range(10):
        if _fetch_products():
            print(f"[init] โหลดสินค้า {len(_product_cache)} รายการ")
            break
        time.sleep(1)
    else:
        print("[warn] Flask ไม่ตอบ")

    threading.Thread(target=_cache_worker, daemon=True).start()

    cam  = CameraStream(src=config.CAMERA_INDEX,
                        width=config.FRAME_WIDTH,
                        height=config.FRAME_HEIGHT,
                        fps=config.FRAME_FPS)
    time.sleep(0.5)
    comm = SerialComm(config.COM_PORT, config.BAUD_RATE)

    last_command   = "-"
    last_barcode   = ""
    last_box       = None
    cooldown_until = 0.0
    attempt        = 0
    state          = "SCANNING"

    # burst ทำงานใน background ไม่บล็อก display
    burst_result   = {"data": None, "box": None, "done": False}
    burst_lock     = threading.Lock()
    burst_running  = threading.Event()

    def burst_worker():
        while True:
            burst_running.wait()
            burst_running.clear()

            # เก็บ BURST_SIZE frames
            frames = []
            for _ in range(BURST_SIZE):
                ret, f = cam.get_frame()
                if ret and f is not None:
                    frames.append(f.copy())
                if BURST_DELAY > 0:
                    time.sleep(BURST_DELAY)

            data, box = decode_burst(frames,
                                     config.ROI_X, config.ROI_Y,
                                     config.ROI_W, config.ROI_H)
            with burst_lock:
                burst_result["data"] = data
                burst_result["box"]  = box
                burst_result["done"] = True

    threading.Thread(target=burst_worker, daemon=True).start()

    # kick off burst แรก
    burst_running.set()

    print("\nระบบพร้อม! เริ่มแสกน...\n")

    while True:
        ret, frame = cam.get_frame()
        if not ret or frame is None:
            continue

        now = time.time()

        # ── check cooldown ─────────────────────────────────────────
        if now < cooldown_until:
            remaining = cooldown_until - now
            state = "COOLDOWN"
            cv2.putText(frame, f"cooldown {remaining:.1f}s", (10, 110),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 150, 0), 1)
        else:
            # ── check burst result ─────────────────────────────────
            with burst_lock:
                done = burst_result["done"]
                data = burst_result["data"]
                box  = burst_result["box"]
                if done:
                    burst_result["done"] = False

            if done:
                attempt += 1
                if data:
                    # ได้บาร์โค้ด!
                    command      = classify(data)
                    comm.send(command)
                    last_barcode = data
                    last_command = f"{command} ({data})"
                    last_box     = box

                    p          = get_product(data)
                    pname      = p["product_name"] if p else data
                    lane_label = p["lane_label"]   if p else "-"
                    print(f"[{time.strftime('%H:%M:%S')}] ✅ attempt={attempt} "
                          f"{data} → {command} ({pname})")
                    log_scan(barcode=data, product_name=pname, lane_label=lane_label)

                    cooldown_until = now + config.SCAN_COOLDOWN
                    attempt = 0
                    state   = "FOUND"
                else:
                    # ไม่ได้ → burst ใหม่ทันที
                    state = "SCANNING"
                    burst_running.set()
            else:
                state = "SCANNING"

        # ESP32 response
        resp = comm.read_response()
        if resp:
            print(f"[ESP32] {resp}")

        # reset box หลัง cooldown
        if now >= cooldown_until and state != "COOLDOWN":
            if state == "FOUND":
                state    = "SCANNING"
                last_box = None
                burst_running.set()

        draw_ui(frame, state, last_command, last_barcode, last_box, attempt)
        cv2.imshow("Burst SR Test", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cam.stop()
    comm.close()
    cv2.destroyAllWindows()
    print("\nปิดระบบเรียบร้อย")


if __name__ == "__main__":
    main()