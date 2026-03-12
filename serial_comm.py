# ============================================================
#  serial_comm.py  —  ส่งคำสั่งไป ESP32 ผ่าน Serial UART
# ============================================================

import serial
import serial.tools.list_ports
import time


def list_ports() -> list[str]:
    """แสดง COM port ที่มีอยู่ทั้งหมด — ใช้ debug หา port ของ ESP32"""
    ports = serial.tools.list_ports.comports()
    return [p.device for p in ports]


class SerialComm:
    def __init__(self, port: str, baudrate: int = 115200):
        try:
            self.ser = serial.Serial(port, baudrate, timeout=0)  # non-blocking
            time.sleep(2)  # รอ ESP32 reset หลัง connect
            print(f"[Serial] เชื่อมต่อ {port} @ {baudrate} baud สำเร็จ!")
        except serial.SerialException as e:
            print(f"[Serial] ERROR: {e}")
            print(f"[Serial] Port ที่มีอยู่: {list_ports()}")
            raise

    # ------------------------------------------------------------------ #
    def send(self, command: str):
        """
        ส่งคำสั่งไป ESP32 เช่น send("A") หรือ send("UNKNOWN")
        ต่อท้ายด้วย \\n เสมอ เพื่อให้ ESP32 รู้ว่าจบข้อความ
        """
        msg = f"{command}\n".encode()
        self.ser.write(msg)
        print(f"[Serial] ส่ง → '{command}'")

    # ------------------------------------------------------------------ #
    def read_response(self) -> str | None:
        """อ่าน response จาก ESP32 (ถ้ามี) — non-blocking"""
        if self.ser.in_waiting:
            line = self.ser.readline().decode("utf-8", errors="ignore").strip()
            if line:
                return line
        return None

    # ------------------------------------------------------------------ #
    def close(self):
        self.ser.close()
        print("[Serial] ปิด Serial แล้ว")
