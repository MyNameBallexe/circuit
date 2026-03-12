# ============================================================
#  tools/find_camera.py  —  หา index ของกล้องที่ต่ออยู่
#  รันก่อนเพื่อดูว่า webcam อยู่ที่ index ไหน
# ============================================================

import cv2

print("กำลังหากล้อง...\n")

found = []
for i in range(6):
    cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
    if cap.isOpened():
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        print(f"  ✅ index {i} — {w}x{h}")
        found.append(i)
        cap.release()
    else:
        print(f"  ❌ index {i} — ไม่มีกล้อง")

print(f"\nพบกล้องทั้งหมด {len(found)} ตัว: {found}")
print("→ นำ index ที่ต้องการไปใส่ใน config.py ที่ CAMERA_INDEX")
