# Barcode Sorting System

## โครงสร้างไฟล์

```
barcode_sorter/
│
├── main.py              ← รันตัวนี้เพื่อเริ่มระบบ
├── config.py            ← ตั้งค่าทุกอย่างที่นี่
├── camera.py            ← จัดการกล้อง (Thread)
├── barcode_reader.py    ← decode บาร์โค้ด
├── serial_comm.py       ← ส่งคำสั่งไป ESP32
├── esp32_sorter.ino     ← อัพโหลดลง ESP32
│
└── tools/
    ├── find_camera.py   ← หา index กล้อง
    ├── find_roi.py      ← เลือกพื้นที่แสกน
    ├── find_port.py     ← หา COM port ของ ESP32
    ├── test_barcode.py  ← ทดสอบแสกนอย่างเดียว
    └── test_serial.py   ← ทดสอบส่งคำสั่ง ESP32
```

---

## ขั้นตอนการติดตั้ง

### 1. ติดตั้ง Library
```bash
# Windows
pip install opencv-python pyzbar pyserial

# Linux
sudo apt install libzbar0
pip install opencv-python pyzbar pyserial

# Mac
brew install zbar
pip install opencv-python pyzbar pyserial
```

### 2. หา index กล้อง
```bash
python tools/find_camera.py
```
นำ index ไปใส่ใน `config.py → CAMERA_INDEX`

### 3. หา COM port ของ ESP32
```bash
python tools/find_port.py
```
นำ port ไปใส่ใน `config.py → COM_PORT`

### 4. อัพโหลดโค้ดลง ESP32
- เปิด `esp32_sorter.ino` ใน Arduino IDE
- ติดตั้ง Library: **ESP32Servo**
- เลือก Board: **ESP32 Dev Module**
- อัพโหลด

### 5. เลือกพื้นที่แสกน (ROI)
```bash
python tools/find_roi.py
```
นำค่าไปใส่ใน `config.py → ROI_X, ROI_Y, ROI_W, ROI_H`

### 6. ใส่บาร์โค้ดสินค้าใน config.py
```python
PRODUCT_MAP = {
    "8850999000001": "A",
    "8850999000002": "B",
}
```

### 7. ทดสอบทีละส่วน
```bash
python tools/test_barcode.py   # ทดสอบกล้อง+แสกน (ยังไม่ต้อง ESP32)
python tools/test_serial.py    # ทดสอบส่งคำสั่ง ESP32
```

### 8. รันระบบจริง
```bash
python main.py
```

---

## Delay รวม

| ขั้นตอน | เวลา |
|---|---|
| Camera Thread (30fps) | ~33ms |
| Crop + Grayscale | ~2ms |
| pyzbar decode | ~10ms |
| Serial send | < 1ms |
| ESP32 process | < 1ms |
| **รวม** | **~46ms** |
