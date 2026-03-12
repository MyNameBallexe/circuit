# ============================================================
#  tools/find_roi.py  —  ลาก mouse เพื่อเลือกพื้นที่แสกน (ROI)
#  แล้วนำค่าที่ได้ไปใส่ใน config.py
# ============================================================

import cv2
import sys
sys.path.append("..")
import config

cap = cv2.VideoCapture(config.CAMERA_INDEX, cv2.CAP_DSHOW)
cap.set(cv2.CAP_PROP_FRAME_WIDTH,  config.FRAME_WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)

ret, frame = cap.read()
cap.release()

if not ret:
    print("ไม่สามารถเปิดกล้องได้ ตรวจสอบ CAMERA_INDEX ใน config.py")
    exit()

print("ลาก mouse เพื่อเลือกพื้นที่แสกน")
print("กด ENTER หรือ SPACE เพื่อยืนยัน | กด C เพื่อยกเลิก\n")

roi = cv2.selectROI("เลือกพื้นที่แสกน (ROI)", frame, showCrosshair=True)
cv2.destroyAllWindows()

x, y, w, h = roi
if w == 0 or h == 0:
    print("ไม่ได้เลือก ROI")
else:
    print(f"\n✅ ROI ที่เลือก:")
    print(f"   ROI_X = {x}")
    print(f"   ROI_Y = {y}")
    print(f"   ROI_W = {w}")
    print(f"   ROI_H = {h}")
    print(f"\n→ นำค่าด้านบนไปใส่ใน config.py")
