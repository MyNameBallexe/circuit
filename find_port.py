# ============================================================
#  tools/find_port.py  —  หา COM port ของ ESP32
#  รันก่อนต่อ ESP32 และหลังต่อ เพื่อดูว่า port ไหนเพิ่มขึ้นมา
# ============================================================

import serial.tools.list_ports

ports = serial.tools.list_ports.comports()

if not ports:
    print("ไม่พบ COM port ใดเลย ลองเสียบ USB ของ ESP32 แล้วรันใหม่")
else:
    print(f"พบ {len(ports)} COM port:\n")
    for p in ports:
        print(f"  📌 {p.device}")
        print(f"     Description : {p.description}")
        print(f"     Manufacturer: {p.manufacturer}")
        print()

print("→ นำ port ของ ESP32 ไปใส่ใน config.py ที่ COM_PORT")
