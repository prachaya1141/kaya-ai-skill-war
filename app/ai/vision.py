"""อ่านรูป: classify ขั้นแรกของ pipeline แจ้งรับ · AI เสนอเท่านั้น น้ำหนักคำนวณด้วยโค้ด"""
from typing import Literal

from pydantic import BaseModel

from app.ai import provider
from app.core import db

Material = Literal["PET", "HDPE", "OTHER_PL", "CARDBOARD", "PAPER", "ALU", "STEEL", "GLASS", "REJECT"]
MAX_PER_SIZE = {"S": 60, "M": 150, "L": 300}


class Item(BaseModel):
    material: Material
    count: int


class Box(BaseModel):
    x: float
    y: float
    w: float
    h: float


class Container(BaseModel):
    name: str
    box: Box
    container_type: Literal["bag", "bin", "box", "pile", "other"]
    size: Literal["S", "M", "L"]
    count_mode: Literal["exact", "estimated"]
    visibility: Literal["full", "partial"]
    mixed: bool
    items: list[Item]
    prep_advice: str


class Analysis(BaseModel):
    observation: str
    summary: str
    confidence: float
    retake_advice: str
    containers: list[Container]


SYSTEM = (
    "คุณช่วยดูรูปถุง/ภาชนะขยะรีไซเคิลของครัวเรือนในกรุงเทพฯ แล้วตอบเป็น JSON ตาม schema เท่านั้น\n"
    "observation: เขียนอังกฤษสั้น ๆ ก่อน; summary และ prep_advice เป็นภาษาไทยสั้น ๆ\n"
    "แยกทีละภาชนะ (ถุง ถัง กล่อง กอง) ใส่ box เป็นสัดส่วน 0–1 ของภาพ (x,y มุมซ้ายบน w,h ขนาด)\n"
    "items: นับชิ้นต่อวัสดุ PET(ขวดน้ำใส) HDPE(ขวดขุ่น) OTHER_PL CARDBOARD PAPER ALU(กระป๋อง) STEEL GLASS REJECT(รีไซเคิลไม่ได้)\n"
    "ถ้าไม่แน่ใจให้ count_mode เป็น estimated ห้ามเดาน้ำหนักหรือราคา ถ้ารูปไม่ชัดให้ใส่ retake_advice"
)


def _box(b: Box):
    v = [b.x, b.y, b.w, b.h]
    if max(v) > 1.0:  # กรอบ 0–1000
        v = [x / 1000.0 for x in v]
    x, y, w, h = v
    if min(v) < 0 or w <= 0 or h <= 0 or x + w > 1.02 or y + h > 1.02:
        return None
    return {"x": round(x, 4), "y": round(y, 4), "w": round(min(w, 1 - x), 4), "h": round(min(h, 1 - y), 4)}


def validate(a: Analysis, kg_per_piece: dict) -> list[dict]:
    """ตรวจผลซ้ำ: ตัด count<=0, จำกัดชิ้นตามขนาด, กอง/เห็นบางส่วน/เกิน 20 = ประมาณ, แปลงกรอบ"""
    bags = []
    for i, c in enumerate(a.containers[:26]):
        merged: dict[str, int] = {}
        for it in c.items:
            if it.count > 0:
                merged[it.material] = merged.get(it.material, 0) + it.count
        cap = MAX_PER_SIZE[c.size]
        total = sum(merged.values())
        if total > cap:
            merged = {m: max(1, n * cap // total) for m, n in merged.items()}
            total = sum(merged.values())
        est = (c.count_mode == "estimated" or c.container_type == "pile"
               or c.visibility == "partial" or total > 20)
        items = [{"material": m, "count": n} for m, n in merged.items()]
        bags.append({
            "letter": chr(65 + i), "label": c.name.strip() or f"ถุง {chr(65 + i)}", "box": _box(c.box),
            "container_type": c.container_type, "size": c.size, "mixed": c.mixed or len(items) > 1,
            "count_mode": "estimated" if est else "exact", "visibility": c.visibility,
            "items": items, "prep_advice": c.prep_advice,
            "est_kg": round(sum(it["count"] * kg_per_piece.get(it["material"], 0) for it in items), 3),
        })
    return bags


def _kg_map() -> dict:
    try:
        return {m["code"]: m["kg_per_piece"] for m in db.q("SELECT code,kg_per_piece FROM materials")}
    except Exception:
        return {}


def _manual(notes, mode="manual"):
    return {"mode": mode, "model": "", "bags": [{
        "letter": "A", "label": "ถุง A", "box": None, "container_type": "bag", "size": "M", "mixed": False,
        "count_mode": "exact", "visibility": "full", "items": [], "est_kg": 0.0, "prep_advice": ""}],
        "notes": notes, "examples_used": 0, "hints_used": 0}


def analyze_photo(photo_id, user_id, trace_id=None, examples=(), hints=()) -> dict:
    row = db.one("SELECT image, thumb FROM photos WHERE id=?", (photo_id,))
    if not row:
        return _manual(["ไม่พบรูป กรุณาอัปโหลดใหม่"])
    img = row.get("image") or row.get("thumb")
    extra = ("คำใบ้จากข้อมูลที่คนยืนยันแล้ว (ใช้ประกอบเท่านั้น ให้ยึดสิ่งที่เห็นในรูป):\n" + "\n".join("- " + h for h in hints)) if hints else ""
    res = provider.call("vision", Analysis, SYSTEM, "นับถุงและวัสดุในรูปนี้", image=img, user_id=user_id,
                        examples=[(e["image"], e["answer"]) for e in examples], system_extra=extra, trace_id=trace_id, step="classify", summary="อ่านรูปแยกถุงและนับชิ้น")
    if not res["ok"]:
        notes = []
        if res["provider"] == "none":
            notes.append("ยังไม่มี AI ที่ใช้ได้ " + (res["error"] or "กรอกจำนวนเองได้เลย"))
        elif res["provider"] != "off":
            notes.append("AI อ่านรูปไม่สำเร็จ: " + res["error"] + " — กรอกจำนวนเองได้เลย")
        return _manual(notes)
    bags = validate(res["parsed"], _kg_map())
    notes = [n for n in (res["parsed"].retake_advice,) if n and n.strip()]
    mode = {"ollama": "ai_local", "claude": "ai", "mock": "mock"}[res["provider"]]
    if not bags:
        notes.append("AI มองไม่เห็นถุงในรูป เพิ่มถุงเองได้")
        out = _manual(notes, mode)
        out["model"] = res["model"]
        return out
    return {"mode": mode, "model": res["model"], "bags": bags, "notes": notes, "summary": res["parsed"].summary,
            "ms": res["ms"], "examples_used": len(examples), "hints_used": len(hints)}
