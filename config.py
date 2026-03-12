# ============================================================
#  config.py  —  ตั้งค่าระบบทั้งหมดที่นี่ที่เดียว
# ============================================================

# --- กล้อง ---
CAMERA_INDEX = 1
FRAME_WIDTH  = 720
FRAME_HEIGHT = 480
FRAME_FPS    = 30

# --- ROI (พื้นที่แสกน) ---
ROI_X = 150
ROI_Y = 100
ROI_W = 340
ROI_H = 280

# --- Serial / ESP32 ---
COM_PORT  = 'COM10'
BAUD_RATE = 115200

# --- Cooldown (วินาที) ---
SCAN_COOLDOWN = 3.0

# --- กันค่าซ้ำ ---
CONFIRM_FRAMES = 3

# --- ตาราง Barcode → คำสั่ง ESP32 ---
PRODUCT_MAP = {
    "Ballkung": "123",
    "Moment":   "456",
    "Mind":     "789",
}

# คำสั่งที่ส่งเมื่อไม่รู้จักบาร์โค้ด
UNKNOWN_COMMAND = "UNKNOWN"

# ================================================================
#  PRODUCT_INFO  —  ข้อมูลสินค้าสำหรับ log ลง Excel / Web
# ================================================================
PRODUCT_INFO = {
    "Ballkung": {"name": "Ballkung", "category": "-", "quantity": 1},
    "Moment":   {"name": "Moment",   "category": "-", "quantity": 1},
    "Mind":     {"name": "Mind",     "category": "-", "quantity": 1},
}