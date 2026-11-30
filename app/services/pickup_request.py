"""สูตรคำนวณคำขอรับของ (ฟังก์ชันบริสุทธิ์ ไม่แตะฐานข้อมูล)

ค่าตัวอย่าง (กก./ชิ้น ราคา) รับเข้ามาเป็นพารามิเตอร์ materials:
    {code: {"price_per_kg": float, "kg_per_piece": float, ...}}
ค่าที่มาจากเกณฑ์ผู้ดูแลรับเป็น criteria (dict) ไม่เขียนตัวเลขลงในโค้ดนี้
"""
import math
import secrets

# ตัวอักษรของ code6: ตัด 0 O 1 I ออก (เป็นชุดตัวอักษร ไม่ใช่ค่าตัวอย่างทางธุรกิจ)
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODE_LEN = 6


def money(x: float) -> float:
    """ปัดครึ่งขึ้น 2 ตำแหน่ง"""
    return math.floor(x * 100 + 0.5) / 100


def bag_units(size: str, size_units: dict) -> int:
    """หน่วยของถุงตามขนาด (size_units เช่น {"S":..,"M":..,"L":..} มาจากค่าคงที่ของระบบ)"""
    if size not in size_units:
        raise ValueError(f"ขนาดถุงไม่ถูกต้อง: {size}")
    return int(size_units[size])


def request_units(bags: list[dict], size_units: dict) -> int:
    return sum(bag_units(b["size"], size_units) for b in bags)


def bag_est_kg(items: list[dict], materials: dict) -> float:
    """น้ำหนักประมาณ = จำนวนชิ้น × กก./ชิ้นของวัสดุ"""
    total = 0.0
    for it in items:
        m = materials.get(it["material"])
        if not m:
            continue
        total += max(0, int(it.get("count", 0))) * float(m["kg_per_piece"])
    return round(total, 3)


def bag_est_value(items: list[dict], materials: dict) -> float:
    """มูลค่า = น้ำหนักของแต่ละวัสดุ × ราคารับซื้อ (เฉพาะวัสดุที่รับ)"""
    total = 0.0
    for it in items:
        m = materials.get(it["material"])
        if not m or not m.get("accepted", 1):
            continue
        total += max(0, int(it.get("count", 0))) * float(m["kg_per_piece"]) * float(m["price_per_kg"])
    return money(total)


def request_totals(bags: list[dict], materials: dict, size_units: dict) -> dict:
    kg = sum(bag_est_kg(b.get("items", []), materials) for b in bags)
    value = sum(bag_est_value(b.get("items", []), materials) for b in bags)
    return {
        "units": request_units(bags, size_units),
        "est_kg": round(kg, 3),
        "est_value": money(value),
    }


def request_flags(bags: list[dict], est_kg: float, criteria: dict, ai_mode: str = "") -> list[str]:
    """ธงตอนสร้างคำขอ ตามเกณฑ์ผู้ดูแล

    criteria: min_kg, mixed_policy ("accept"|"flag"|"reject")
    bag: {"mixed": bool, "accepted": bool}
    """
    flags: list[str] = []
    min_kg = criteria.get("min_kg")
    if min_kg is not None and est_kg < float(min_kg):
        flags.append("below_min")
    if any(b.get("mixed") for b in bags) and criteria.get("mixed_policy", "flag") != "accept":
        flags.append("mixed")
    if any(b.get("accepted") is False for b in bags):
        flags.append("bag_rejected")
    if ai_mode == "mock":
        flags.append("mock_ai")
    return flags


def new_code6(rng=None) -> str:
    pick = (rng or secrets).choice
    return "".join(pick(CODE_ALPHABET) for _ in range(CODE_LEN))


def bag_letter(index: int) -> str:
    """0→A, 1→B, ... 25→Z, 26→AA"""
    s = ""
    n = index
    while True:
        s = chr(ord("A") + n % 26) + s
        n = n // 26 - 1
        if n < 0:
            return s


def bag_label(request_id: int, index: int) -> str:
    return f"{request_id}-{bag_letter(index)}"


def qr_text(request_id: int, code6: str) -> str:
    return f"YK1:{request_id}:{code6}"


def parse_qr(text: str) -> dict | None:
    """คืน {id, code} หรือ None ถ้ารูปแบบไม่ใช่ YK1"""
    parts = (text or "").strip().split(":")
    if len(parts) != 3 or parts[0] != "YK1" or not parts[1].isdigit():
        return None
    return {"id": int(parts[1]), "code": parts[2].upper()}


def is_past_window(date_iso: str, window_end_hhmm: str, today_iso: str, now_hhmm: str) -> bool:
    """ช่วงนัดผ่านไปแล้วหรือไม่ (เฉพาะวันนี้หรือวันที่ผ่านมา) เทียบสตริง ISO / HH:MM"""
    if date_iso < today_iso:
        return True
    if date_iso > today_iso:
        return False
    return window_end_hhmm <= now_hhmm
