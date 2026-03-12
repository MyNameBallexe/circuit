# ============================================================
#  tools/test_serial.py  —  ทดสอบส่งคำสั่งไป ESP32 โดยตรง
#  ใช้ตรวจสอบว่า Servo/LED ทำงานถูกต้องก่อนรัน main.py
# ============================================================

import sys
import time
sys.path.append("..")
import config
from serial_comm import SerialComm

print(f"เชื่อมต่อ {config.COM_PORT}...")
comm = SerialComm(config.COM_PORT, config.BAUD_RATE)

print("\nคำสั่งที่ใช้ได้:")
print("  1  → ส่งคำสั่ง 123")
print("  2  → ส่งคำสั่ง 456")
print("  3  → ส่งคำสั่ง 789")
print("  u  → ส่งคำสั่ง UNKNOWN")
print("  q  → ออก\n")

while True:
    key = input("ใส่คำสั่ง: ").strip().lower()

    if key == '1':
        comm.send("123")
    elif key == '2':
        comm.send("456")
    elif key == '3':
        comm.send("789")
    elif key == 'u':
        comm.send("UNKNOWN")
    elif key == 'q':
        break
    else:
        print("ไม่รู้จักคำสั่ง (1/2/3/u/q)")
        continue

    # รอ response จาก ESP32
    time.sleep(0.1)
    for _ in range(10):  # รอสูงสุด 1 วินาที
        resp = comm.read_response()
        if resp:
            print(f"[ESP32]: {resp}")
        time.sleep(0.1)

comm.close()
print("ปิดแล้ว")

