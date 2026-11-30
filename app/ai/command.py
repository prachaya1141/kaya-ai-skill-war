"""คำสั่งผู้จัดรถ: ตัวแปลงแบบกฎ (W1) · W3 จะเพิ่ม AI pipeline (run_command)"""
import re

_TH_NUM = {"หนึ่ง": 1, "เอ็ด": 1, "สอง": 2, "ยี่": 2, "สาม": 3, "สี่": 4, "ห้า": 5, "หก": 6, "เจ็ด": 7, "แปด": 8, "เก้า": 9}
_DIGITS = str.maketrans("๐๑๒๓๔๕๖๗๘๙", "0123456789")

_OFF = ["ลาป่วย", "ลากิจ", "ลา", "ป่วย", "เสีย", "พัง", "ซ่อม", "ยางแตก", "ชน", "อุบัติเหตุ", "หยุด", "ไม่มา", "มาไม่ได้", "ปิดรถ", "ปิด"]
_ON = ["กลับมา", "หายแล้ว", "ซ่อมเสร็จ", "ใช้ได้แล้ว", "พร้อมแล้ว", "พร้อมใช้", "มาแล้ว", "เปิดรถ", "เปิด"]
_REPLAN = ["จัดเส้นทางใหม่", "จัดใหม่", "จัดรถใหม่", "คำนวณใหม่", "วางแผนใหม่", "จัดเส้นทาง", "replan"]
_WEATHER = ["ฝนตก", "ฝน", "น้ำท่วม", "รถติด", "พายุ"]


def _vehicle_number(text: str):
    t = text.translate(_DIGITS)
    m = re.search(r"(?:คันที่|คัน|กระบะ|รถ)\s*(?:ที่\s*)?(\d+)", t)
    if m:
        return int(m.group(1))
    m = re.search(r"(?:คันที่|คัน|กระบะ|รถที่)\s*(" + "|".join(_TH_NUM) + ")", t)
    if m:
        return _TH_NUM[m.group(1)]
    return None


def _resolve(n, vehicle_ids):
    if n is None:
        return None
    ids = list(vehicle_ids or [])
    if n in ids:
        return n
    if str(n) in [str(i) for i in ids]:
        return next(i for i in ids if str(i) == str(n))
    return ids[n - 1] if 1 <= n <= len(ids) else None


def parse_rules(text, vehicle_ids):
    """-> {action, vehicle_id, reason}  action: deactivate_vehicle | activate_vehicle | replan | unknown"""
    t = (text or "").strip()
    n = _vehicle_number(t)
    vid = _resolve(n, vehicle_ids)
    has = lambda ws: any(w in t for w in ws)
    if has(_ON) and not has(["ไม่กลับ"]):
        if vid is not None:
            return {"action": "activate_vehicle", "vehicle_id": vid, "reason": f"กลับมาพร้อมใช้งาน: {t}"}
    if has(_OFF) and vid is not None:
        return {"action": "deactivate_vehicle", "vehicle_id": vid, "reason": t}
    if has(_REPLAN) or has(_WEATHER):
        return {"action": "replan", "vehicle_id": None, "reason": t}
    return {"action": "unknown", "vehicle_id": None, "reason": t}


def propose(text, d, user_id=None):
    """W2: เสนอคำสั่งด้วยตัวแปลงแบบกฎ (ไม่ใช่ AI) · W3 แทนด้วย run_command"""
    from app.core import db
    vids = [v["id"] for v in db.q("SELECT id FROM vehicles ORDER BY id")]
    p = parse_rules(text, vids)
    names = {v["id"]: v["name"] for v in db.q("SELECT id,name FROM vehicles")}
    label = {"deactivate_vehicle": "ปิดรถ", "activate_vehicle": "เปิดรถ", "replan": "จัดเส้นทางใหม่"}
    if p["action"] == "unknown":
        explanation = "ตัวแปลงแบบกฎไม่เข้าใจคำสั่งนี้ ลองระบุหมายเลขรถ เช่น \"รถคันที่ 2 เสีย\""
    else:
        v = f" {names.get(p['vehicle_id'], '')}" if p["vehicle_id"] is not None else ""
        explanation = f"เสนอ: {label[p['action']]}{v} แล้วจัดเส้นทางวันที่ {d} ใหม่ กดยืนยันเพื่อดำเนินการ"
    return {**p, "explanation": explanation, "mode": "rules", "date": d, "steps": [], "trace_id": None}
