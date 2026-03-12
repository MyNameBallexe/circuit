# ============================================================
#  tools/test_barcode.py  —  ทดสอบแสกนบาร์โค้ดอย่างเดียว
#  ยังไม่ต้องต่อ ESP32 ใช้ดูว่ากล้องอ่านบาร์โค้ดได้ไหม
# ============================================================

import cv2
import sys
sys.path.append("..")
import config
from camera         import CameraStream
from barcode_reader import decode
import time

cam = CameraStream(config.CAMERA_INDEX, config.FRAME_WIDTH, config.FRAME_HEIGHT, config.FRAME_FPS)
time.sleep(1)

print("ทดสอบแสกนบาร์โค้ด... กด Q เพื่อออก\n")

while True:
    ret, frame = cam.get_frame()
    if not ret or frame is None:
        continue

    results = decode(frame,
                     config.ROI_X, config.ROI_Y,
                     config.ROI_W, config.ROI_H)

    for r in results:
        print(f"บาร์โค้ด: {r.data}  ({r.btype})")
        cv2.rectangle(frame, (r.x, r.y), (r.x+r.w, r.y+r.h), (0,255,0), 2)
        cv2.putText(frame, r.data, (r.x, r.y-8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)

    # วาดกรอบ ROI
    cv2.rectangle(frame,
                  (config.ROI_X, config.ROI_Y),
                  (config.ROI_X+config.ROI_W, config.ROI_Y+config.ROI_H),
                  (255,100,0), 2)

    cv2.imshow("Test Barcode", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cam.stop()
cv2.destroyAllWindows()
