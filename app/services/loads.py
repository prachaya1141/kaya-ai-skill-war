"""สูตรของบนรถและยอดเงินตอนส่งโรงงาน (ฟังก์ชันบริสุทธิ์ ไม่แตะฐานข้อมูล)

รูปข้อมูลที่รับ:
- bag: {"items": [{"material", "count"}] (list หรือ JSON string), "actual_kg", "found"}
- materials: {code: {"kg_per_piece", "factory", ...}} (dict ตามรหัสวัสดุ)
- prices: {material: ราคาต่อ กก. หรือ None}
"""
import json
import math

# ค่าตัวอย่าง: ระยะสแกนไกลจากหมุดปลายทาง (เมตร) ปรับได้ผ่านพารามิเตอร์
SCAN_FAR_M = 150
# น้ำหนักที่ชั่งต่างจากบนรถเกินสัดส่วนนี้ = ธง weight_diff
WEIGHT_DIFF_RATIO = 0.05
EPS = 1e-9


def money(x):
    """ปัดครึ่งขึ้น 2 ตำแหน่ง"""
    return math.floor(float(x) * 100 + 0.5) / 100


def _items(bag):
    it = bag.get("items")
    if isinstance(it, str):
        try:
            it = json.loads(it)
        except ValueError:
            it = []
    return it or []


def _est_by_material(bag, materials):
    est = {}
    for it in _items(bag):
        m = it.get("material")
        w = float(it.get("count") or 0) * float((materials.get(m) or {}).get("kg_per_piece") or 0)
        if m and w > 0:
            est[m] = est.get(m, 0.0) + w
    return est


def split_actual_kg(bags, materials):
    """แบ่งน้ำหนักจริงของแต่ละถุงตามสัดส่วนน้ำหนักประมาณของวัสดุ -> {material: kg}
    ถุงที่ไม่มีน้ำหนักจริง/ไม่มีวัสดุ/คนขับกด "ไม่พบ" (found เป็น 0/False) ข้าม
    วัสดุตัวสุดท้ายของถุงรับเศษที่เหลือ ผลรวมจึงตรงกับน้ำหนักจริงเสมอ"""
    out = {}
    for bag in bags:
        if bag.get("found") in (0, False):
            continue
        actual = bag.get("actual_kg")
        if not actual or float(actual) <= 0:
            continue
        actual = float(actual)
        est = _est_by_material(bag, materials)
        if not est:
            mats = [it.get("material") for it in _items(bag) if it.get("material")]
            est = {m: 1.0 for m in dict.fromkeys(mats)}
        if not est:
            continue
        total = sum(est.values())
        keys = list(est)
        left = actual
        for i, m in enumerate(keys):
            kg = left if i == len(keys) - 1 else round(actual * est[m] / total, 3)
            left = round(left - kg, 6)
            out[m] = round(out.get(m, 0.0) + kg, 3)
    return out


def loads_by_destination(bags, materials):
    """ของบนรถแยกตามปลายทาง -> {factory: {material: kg}} (วัสดุที่ไม่มีปลายทางไม่นับ)"""
    out = {}
    for m, kg in split_actual_kg(bags, materials).items():
        dest = (materials.get(m) or {}).get("factory")
        if not dest or kg <= 0:
            continue
        d = out.setdefault(dest, {})
        d[m] = round(d.get(m, 0.0) + kg, 3)
    return out


def dropoff_amount(items, prices):
    """items: [{material, weighed_kg}] -> {amount, items:[{material, weighed_kg, price_per_kg, amount}]}
    ไม่มีราคา = price_per_kg เป็น None และยอดของแถวนั้น 0"""
    lines = []
    total = 0.0
    for it in items:
        m = it.get("material")
        kg = float(it.get("weighed_kg") or 0)
        p = prices.get(m)
        amt = money(kg * float(p)) if p is not None else 0.0
        total += amt
        lines.append({"material": m, "weighed_kg": kg,
                      "price_per_kg": None if p is None else float(p), "amount": amt})
    return {"amount": money(total), "items": lines}


def _total(v):
    if isinstance(v, dict):
        return sum(float(x or 0) for x in v.values())
    return float(v or 0)


def dropoff_flags(load_kg, weighed_kg, prices, pay_method, confirm_dist_m, scan_far_m=SCAN_FAR_M):
    """ธงของใบส่งของ: weight_diff, no_price, credit, scan_far
    load_kg / weighed_kg เป็นตัวเลขรวม หรือ dict {material: kg} ก็ได้
    no_price: วัสดุที่ชั่งได้ (>0) ไม่มีราคา; ถ้าส่งเป็นตัวเลขรวม ตรวจว่า prices ว่างทั้งหมด"""
    flags = []
    load, weighed = _total(load_kg), _total(weighed_kg)
    if load > 0:
        if abs(weighed - load) / load > WEIGHT_DIFF_RATIO + EPS:
            flags.append("weight_diff")
    elif weighed > 0:
        flags.append("weight_diff")
    if isinstance(weighed_kg, dict):
        missing = any(float(kg or 0) > 0 and prices.get(m) is None for m, kg in weighed_kg.items())
    else:
        missing = not any(p is not None for p in (prices or {}).values())
    if missing:
        flags.append("no_price")
    if pay_method == "credit":
        flags.append("credit")
    if confirm_dist_m is not None and float(confirm_dist_m) > scan_far_m:
        flags.append("scan_far")
    return flags


def finance_summary(dropoffs, member_values):
    """dropoffs: [{status, amount, load_kg, request_ids?}] ; member_values: {request_id: มูลค่าจ่ายสมาชิก}
    -> {received, member_value, margin, on_vehicle_kg, ...}
    รับแล้ว = Σ amount ของใบ received · มูลค่าจ่ายสมาชิก = เฉพาะคำขอในใบที่รับแล้ว (ของชุดเดียวกัน, นับคำขอละครั้ง)
    ส่วนต่าง = รับแล้ว − มูลค่าจ่ายสมาชิก · ยังอยู่บนรถ = Σ load_kg ของใบที่ยังไม่ received/cancelled"""
    received = 0.0
    on_vehicle = 0.0
    seen = set()
    member_total = 0.0
    n_received = 0
    for d in dropoffs:
        st = d.get("status")
        if st == "received":
            n_received += 1
            received += float(d.get("amount") or 0)
            for rid in d.get("request_ids") or []:
                if rid not in seen:
                    seen.add(rid)
                    member_total += float(member_values.get(rid) or 0)
        elif st != "cancelled":
            on_vehicle += float(d.get("load_kg") or 0)
    received = money(received)
    member_total = money(member_total)
    return {"received": received, "member_value": member_total,
            "margin": money(received - member_total),
            "on_vehicle_kg": round(on_vehicle, 3), "received_count": n_received}
