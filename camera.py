# ============================================================
#  camera.py  —  60fps background capture thread
# ============================================================

import cv2
import threading
import config


class CameraStream:
    def __init__(self, src=0, width=1280, height=720, fps=60):
        # ลอง MSMF ก่อน (Windows native — รองรับ 60fps/720p ได้ดี)
        self.cap = cv2.VideoCapture(src, cv2.CAP_MSMF)
        if not self.cap.isOpened():
            print(f"[Camera] MSMF ไม่ได้ ลอง default backend...")
            self.cap = cv2.VideoCapture(src)

        # ตั้งค่ากล้อง — ต้องทำก่อน read()
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH,  width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.cap.set(cv2.CAP_PROP_FPS,          fps)
        # buffer=1 → get_frame() ได้ frame ล่าสุดเสมอ ไม่ค้างของเก่า
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE,   1)

        # optional: ปรับภาพ
        if hasattr(config, "CAM_BRIGHTNESS"):
            self.cap.set(cv2.CAP_PROP_BRIGHTNESS, config.CAM_BRIGHTNESS)
        if hasattr(config, "CAM_CONTRAST"):
            self.cap.set(cv2.CAP_PROP_CONTRAST,   config.CAM_CONTRAST)
        if hasattr(config, "CAM_EXPOSURE"):
            self.cap.set(cv2.CAP_PROP_EXPOSURE,   config.CAM_EXPOSURE)

        if not self.cap.isOpened():
            raise RuntimeError(f"[Camera] เปิดกล้อง index {src} ไม่ได้")

        # อ่าน frame แรกเพื่อ warm up
        self.ret, self.frame = self.cap.read()

        # แสดงค่าจริงที่กล้องรองรับ
        real_w   = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        real_h   = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        real_fps = self.cap.get(cv2.CAP_PROP_FPS)
        print(f"[Camera] index={src}  {real_w}x{real_h} @ {real_fps:.0f}fps")
        if real_fps < fps * 0.8:
            print(f"[Camera] ⚠️  กล้องรองรับแค่ {real_fps:.0f}fps จริง (ขอ {fps}fps)")
        if real_w < width:
            print(f"[Camera] ⚠️  ความละเอียดจริง {real_w}x{real_h} (ขอ {width}x{height})")

        self.lock    = threading.Lock()
        self.running = True
        self._thread = threading.Thread(target=self._update, daemon=True)
        self._thread.start()

    def _update(self):
        """capture loop — วิ่งเร็วที่สุดเท่าที่กล้องให้"""
        while self.running:
            ret, frame = self.cap.read()
            if ret:
                with self.lock:
                    self.ret   = ret
                    self.frame = frame   # เขียนทับ frame เก่าเสมอ

    def get_frame(self):
        """คืน frame ล่าสุด — ไม่ copy เพื่อประหยัด CPU"""
        with self.lock:
            return self.ret, self.frame

    def stop(self):
        self.running = False
        self._thread.join(timeout=2)
        self.cap.release()
        print("[Camera] ปิดกล้องแล้ว")