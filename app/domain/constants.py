"""ค่าคงที่ของระบบ (ไม่ใช่ค่าตัวอย่าง)"""
MATERIALS = ["PET", "HDPE", "OTHER_PL", "CARDBOARD", "PAPER", "ALU", "STEEL", "GLASS", "REJECT"]

# ช่วงนัดรับ
WINDOWS = [
    {"id": 1, "start": "09:00", "end": "11:00", "label": "09–11"},
    {"id": 2, "start": "11:00", "end": "13:00", "label": "11–13"},
    {"id": 3, "start": "13:00", "end": "15:00", "label": "13–15"},
    {"id": 4, "start": "15:00", "end": "17:00", "label": "15–17"},
]
SHIFT_START = "08:00"
SHIFT_END = "18:00"

BAG_UNITS = {"S": 1, "M": 2, "L": 4}
VEHICLE_CAPACITY_UNITS = 40
PICKUP_DAYS_AHEAD = 6

REQUEST_STATUSES = ["pending", "confirmed", "picked", "delivered"]
DROPOFF_STATUSES = ["open", "arrived", "received", "cancelled"]

PAY_METHODS = [
    {"id": "cash", "label": "เงินสด"},
    {"id": "transfer", "label": "โอน"},
    {"id": "credit", "label": "วางบิล"},
]

CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"  # ไม่มี 0 O 1 I
POINTS_PER_KG = 10


def money(x: float) -> float:
    """ปัดครึ่งขึ้น 2 ตำแหน่ง"""
    import math
    return math.floor(x * 100 + 0.5) / 100
