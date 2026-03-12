import cv2, time

cap = cv2.VideoCapture(2)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
cap.set(cv2.CAP_PROP_FPS, 60)

count = 0
start = time.time()
while time.time() - start < 3:
    ret, _ = cap.read()
    if ret: count += 1

print(f"fps จริง: {count/3:.1f}")
print(f"fps ที่กล้องรายงาน: {cap.get(cv2.CAP_PROP_FPS):.0f}")
cap.release()