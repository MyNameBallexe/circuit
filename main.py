# ============================================================
#  main.py  —  โปรแกรมหลัก รันตัวนี้อย่างเดียวพอ
# ============================================================

import cv2
import time

import config
from camera         import CameraStream
from barcode_reader import decode
from serial_comm    import SerialComm
from logger         import log_scan


def classify(barcode_data: str) -> str:
    """แปลงบาร์โค้ด → คำสั่งสำหรับ ESP32"""
    return config.PRODUCT_MAP.get(barcode_data, config.UNKNOWN_COMMAND)


def draw_ui(frame, results, roi_x, roi_y, roi_w, roi_h, last_cmd):
    """วาด UI บน frame"""

    # กรอบ ROI (สีน้ำเงิน)
    cv2.rectangle(frame,
                  (roi_x, roi_y),
                  (roi_x + roi_w, roi_y + roi_h),
                  (255, 100, 0), 2)
    cv2.putText(frame, "SCAN ZONE",
                (roi_x, roi_y - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 100, 0), 2)

    # กรอบบาร์โค้ดที่เจอ (สีเขียว)
    for r in results:
        cv2.rectangle(frame,
                      (r.x, r.y),
                      (r.x + r.w, r.y + r.h),
                      (0, 255, 0), 2)
        cv2.putText(frame, f"{r.data}",
                    (r.x, r.y - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

    # แสดงคำสั่งล่าสุดมุมบนซ้าย
    cv2.putText(frame, f"Last CMD: {last_cmd}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 200, 255), 2)

    cv2.putText(frame, "กด Q เพื่อหยุด",
                (10, frame.shape[0] - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)

    return frame


def main():
    print("=" * 50)
    print("  Barcode Sorting System")
    print("=" * 50)

    # เปิดกล้อง
    cam = CameraStream(
        src    = config.CAMERA_INDEX,
        width  = config.FRAME_WIDTH,
        height = config.FRAME_HEIGHT,
        fps    = config.FRAME_FPS,
    )
    time.sleep(1)

    # เปิด Serial
    comm = SerialComm(config.COM_PORT, config.BAUD_RATE)

    last_barcode   = ""
    last_scan_time = 0
    last_command   = "-"

    print("\nระบบพร้อม! เริ่มแสกน...\n")

    while True:
        ret, frame = cam.get_frame()
        if not ret or frame is None:
            continue

        # ---- Decode บาร์โค้ด ----
        results = decode(
            frame,
            roi_x = config.ROI_X,
            roi_y = config.ROI_Y,
            roi_w = config.ROI_W,
            roi_h = config.ROI_H,
        )

        now = time.time()

        for r in results:
            # Cooldown ป้องกันส่งซ้ำ
            if r.data != last_barcode or (now - last_scan_time) > config.SCAN_COOLDOWN:
                command = classify(r.data)
                comm.send(command)

                last_barcode   = r.data
                last_scan_time = now
                last_command   = f"{command} ({r.data})"

                print(f"[{time.strftime('%H:%M:%S')}] "
                      f"บาร์โค้ด: {r.data} ({r.btype}) "
                      f"→ คำสั่ง: {command}")

                product_info = config.PRODUCT_INFO.get(r.data, {})
                log_scan(
                    barcode      = r.data,
                    product_name = product_info.get("name",     "Unknown"),
                    category     = product_info.get("category", "-"),
                    quantity     = product_info.get("quantity", 1),
                    lane         = command,
                )

        # ---- อ่าน response จาก ESP32 (ถ้ามี) ----
        resp = comm.read_response()
        if resp:
            print(f"[ESP32] {resp}")

        # ---- วาด UI ----
        frame = draw_ui(frame, results,
                        config.ROI_X, config.ROI_Y,
                        config.ROI_W, config.ROI_H,
                        last_command)

        cv2.imshow("Barcode Sorting System", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # ---- ปิดระบบ ----
    cam.stop()
    comm.close()
    cv2.destroyAllWindows()
    print("\nปิดระบบเรียบร้อย")


if __name__ == "__main__":
    main()