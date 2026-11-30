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


# ---------- W3: AI pipeline สั่งงานผู้จัดรถ (classify → retrieve → generate) ----------
import time
import uuid
from typing import Literal, Optional

from pydantic import BaseModel

ACTIONS = ("deactivate_vehicle", "activate_vehicle", "replan", "unknown")
_LABEL = {"deactivate_vehicle": "ปิดรถ", "activate_vehicle": "เปิดรถ", "replan": "จัดเส้นทางใหม่", "unknown": "ไม่เข้าใจคำสั่ง"}


class Intent(BaseModel):
    action: Literal["deactivate_vehicle", "activate_vehicle", "replan", "unknown"]
    vehicle_id: Optional[int] = None
    reason: str = ""


class Explain(BaseModel):
    text: str


CLASSIFY_SYSTEM = (
    "คุณช่วยผู้จัดรถรีไซเคิลแปลคำสั่งภาษาไทยเป็นเจตนา ตอบ JSON ตาม schema เท่านั้น\n"
    "action: deactivate_vehicle (รถเสีย/ลา/ปิดรถ) | activate_vehicle (รถกลับมา/เปิดรถ) | replan (จัดเส้นทางใหม่ ฝนตก รถติด) | unknown\n"
    "vehicle_id ต้องเป็น id ของรถในรายการที่ให้เท่านั้น (ถ้าผู้ใช้พูดว่า 'คันที่ N' ให้ตรงกับรถลำดับที่ N หรือชื่อรถ) ไม่เกี่ยวกับรถให้เป็น null\n"
    "reason: สรุปเหตุผลสั้น ๆ จากคำสั่ง ห้ามสร้างตัวเลขหรือข้อมูลที่ไม่มีในคำสั่ง"
)
EXPLAIN_SYSTEM = (
    "คุณอธิบายผลกระทบของคำสั่งจัดรถให้ผู้ดูแลเป็นภาษาไทย 1–3 ประโยค ตอบ JSON {\"text\": ...}\n"
    "ใช้เฉพาะตัวเลขในข้อมูลที่ให้ ห้ามคำนวณหรือสร้างตัวเลขเอง ห้ามพูดว่าทำไปแล้ว เพราะเป็นเพียงข้อเสนอรอผู้ดูแลยืนยัน"
)


def _log(prov, model, task, ms, ok, err, user_id, trace_id, step, summary):
    from app.ai import provider
    provider._log(prov, model, task, ms, 0, None, None, ok, err, user_id, trace_id, step, summary)


def _has_row(trace_id, step):
    from app.core import db
    return bool(db.one("SELECT 1 AS x FROM ai_calls WHERE trace_id=? AND step=?", (trace_id, step)))


def _impact(action, vid, vehicles, plan):
    """ตัวเลขผลกระทบ คำนวณด้วยโค้ดทั้งหมด"""
    routes = (plan or {}).get("routes") or []
    per = {}
    for r in routes:
        st = r.get("stops") or []
        per[r.get("vehicle_id")] = {"stops": len(st), "units": sum(int(s.get("units") or 0) for s in st)}
    total_stops = sum(p["stops"] for p in per.values())
    total_units = sum(p["units"] for p in per.values())
    dropped = len((plan or {}).get("dropped") or [])
    f = {"total_stops": total_stops, "total_units": total_units, "dropped_now": dropped, "has_plan": bool(plan)}
    v = next((x for x in vehicles if x["id"] == vid), None)
    if action == "deactivate_vehicle" and v:
        others = [x for x in vehicles if x["id"] != vid and x["active"]]
        cap = sum(int(x["capacity_units"] or 0) for x in others)
        mine = per.get(vid, {"stops": 0, "units": 0})
        f.update(moved_stops=mine["stops"], moved_units=mine["units"], other_active=len(others), other_capacity=cap,
                 over_capacity=total_units > cap)
    elif action == "activate_vehicle" and v:
        f.update(vehicle_capacity=int(v["capacity_units"] or 0), was_active=bool(v["active"]))
    return f


def _template(action, v, f):
    name = v["name"] if v else ""
    if action == "deactivate_vehicle" and v:
        s = f"ปิด{name}: {f['moved_stops']} จุด ({f['moved_units']} หน่วย) ต้องย้ายไปรถอีก {f['other_active']} คัน ความจุรวม {f['other_capacity']} หน่วย"
        s += " อาจเกินความจุ จะมีบางจุดจัดไม่ลง" if f["over_capacity"] else " ยังรับไหว"
        return s
    if action == "activate_vehicle" and v:
        return f"เปิด{name} (ความจุ {f['vehicle_capacity']} หน่วย) แล้วจัดเส้นทางใหม่ ตอนนี้มีจุดจัดไม่ลง {f['dropped_now']} จุด"
    if action == "replan":
        return f"จัดเส้นทางใหม่จากคำขอ {f['total_stops']} จุดที่จัดอยู่ ตอนนี้มีจุดจัดไม่ลง {f['dropped_now']} จุด"
    return "ไม่เข้าใจคำสั่งนี้ ลองระบุหมายเลขรถ เช่น \"รถคันที่ 2 เสีย\""


def run_command(text, d, user_id=None) -> dict:
    from app.ai import provider
    from app.core import db
    from app.services import dispatch
    trace_id = uuid.uuid4().hex[:12]
    steps = []
    vehicles = [{**v, "active": bool(v["active"])} for v in db.q("SELECT id,name,plate,capacity_units,active,inactive_reason FROM vehicles ORDER BY id")]
    vids = [v["id"] for v in vehicles]

    # ---------- classify ----------
    t0 = time.time()
    veh_txt = "\n".join(f"- id {v['id']}: {v['name']} ({'ใช้งาน' if v['active'] else 'ปิดอยู่'})" for v in vehicles)
    res = provider.call("command", Intent, CLASSIFY_SYSTEM, f"รถทั้งหมด:\n{veh_txt}\n\nคำสั่ง: {text}", user_id=user_id,
                        trace_id=trace_id, step="classify", summary="แปลคำสั่งเป็นเจตนา")
    intent, mode, model, note = None, "rules", "", ""
    if res["ok"] and res["provider"] != "mock":
        p = res["parsed"]
        ok_vid = p.vehicle_id in vids if p.vehicle_id is not None else True
        needs_vid = p.action in ("deactivate_vehicle", "activate_vehicle")
        if ok_vid and not (needs_vid and p.vehicle_id is None):
            intent = {"action": p.action, "vehicle_id": p.vehicle_id, "reason": (p.reason or text)[:200]}
            mode = {"ollama": "ai_local", "claude": "ai"}.get(res["provider"], "rules")
            model = res["model"]
        else:
            note = "AI ระบุรถไม่ถูกต้อง จึงใช้ตัวแปลงแบบกฎแทน"
    elif not res["ok"] and res["error"]:
        note = "AI ใช้ไม่ได้: " + res["error"][:150]
    if intent is None:
        intent = parse_rules(text, vids)
    ms = int((time.time() - t0) * 1000)
    csum = f"เจตนา: {_LABEL[intent['action']]}" + (f" รถ id {intent['vehicle_id']}" if intent["vehicle_id"] is not None else "") + (f" · {note}" if note else "")
    if not _has_row(trace_id, "classify"):
        _log("rules", "", "command", ms, True, note, user_id, trace_id, "classify", csum)
    elif mode == "rules":
        db.run("UPDATE ai_calls SET summary=? WHERE trace_id=? AND step='classify'", (csum, trace_id))
    steps.append({"step": "classify", "model": model, "ms": ms, "summary": csum, "mode": mode})

    # ---------- retrieve ----------
    t0 = time.time()
    plan = dispatch.latest_plan(d)
    f = _impact(intent["action"], intent["vehicle_id"], vehicles, plan)
    v = next((x for x in vehicles if x["id"] == intent["vehicle_id"]), None)
    ms = int((time.time() - t0) * 1000)
    rsum = f"ดึงสถานะรถ {len(vehicles)} คัน ใช้งาน {sum(1 for x in vehicles if x['active'])} คัน · แผนวันที่ {d}: {f['total_stops']} จุด {f['total_units']} หน่วย"
    _log("db", "", "command", ms, True, "", user_id, trace_id, "retrieve", rsum)
    steps.append({"step": "retrieve", "model": "", "ms": ms, "summary": rsum, "mode": "db"})

    # ---------- generate ----------
    t0 = time.time()
    fallback = _template(intent["action"], v, f)
    explanation, gmode, gmodel = fallback, "rules", ""
    if intent["action"] != "unknown":
        facts = f"คำสั่งที่เสนอ: {_LABEL[intent['action']]} {v['name'] if v else ''}\nข้อมูลที่ระบบคำนวณ: {f}\nข้อความแม่แบบ: {fallback}"
        g = provider.call("command", Explain, EXPLAIN_SYSTEM, facts, user_id=user_id, trace_id=trace_id,
                          step="generate", summary="อธิบายผลกระทบของคำสั่ง")
        if g["ok"] and g["provider"] != "mock":
            allowed = set()
            for val in list(f.values()) + [v["capacity_units"] if v else None]:
                if isinstance(val, (int, float)) and not isinstance(val, bool):
                    allowed.add(str(int(val)))
            if v:
                allowed.update(re.findall(r"\d+", v["name"]))
            nums = re.findall(r"\d+", g["parsed"].text)
            if all(n in allowed for n in nums) and g["parsed"].text.strip():
                explanation, gmodel = g["parsed"].text.strip(), g["model"]
                gmode = {"ollama": "ai_local", "claude": "ai"}.get(g["provider"], "rules")
            else:
                note = "AI ใส่ตัวเลขที่ระบบไม่ได้ส่งให้ จึงใช้ข้อความแม่แบบ"
    ms = int((time.time() - t0) * 1000)
    gsum = "เขียนคำอธิบายผลกระทบ" if gmode != "rules" else "ใช้ข้อความแม่แบบ (ไม่ใช่ผลจาก AI)"
    if not _has_row(trace_id, "generate"):
        _log("rules", "", "command", ms, True, "", user_id, trace_id, "generate", gsum)
    steps.append({"step": "generate", "model": gmodel, "ms": ms, "summary": gsum, "mode": gmode})

    return {**intent, "explanation": explanation, "explanation_mode": gmode, "mode": mode, "date": d,
            "impact": f, "steps": steps, "trace_id": trace_id}
