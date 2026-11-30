"""ขั้น retrieve ของ AI pipeline: ค้นข้อมูลอ้างอิงใน app/knowledge/ และดึงราคา/โรงงานจากฐานข้อมูล"""
import json
import re
import threading
import time
from pathlib import Path

from app.core import db

DIR = Path(__file__).resolve().parent.parent / "knowledge"
_lock = threading.Lock()
_docs: list[dict] | None = None


def _grams(text: str) -> set[str]:
    out: set[str] = set()
    for w in re.split(r"[\s,.;:!?()\[\]{}\"'/\\|\-–—_]+", (text or "").lower()):
        if not w:
            continue
        if len(w) <= 3:
            out.add(w)
        for n in (2, 3):
            for i in range(len(w) - n + 1):
                out.add(w[i:i + n])
    return out


# คำพ้องที่คนพิมพ์บ่อย ขยายคำค้นให้เจอเอกสารที่ใช้คำต่าง (ไม่ใช่ข้อเท็จจริง ใช้ช่วยค้นเท่านั้น)
_SYN = {
    "น้ำมัน": "ไขมัน", "มัน": "ไขมัน", "สเปรย์": "อันตราย", "แบตเตอรี่": "อันตราย", "ถ่าน": "อันตราย",
    "กล่องนม": "เครื่องดื่ม", "ยูเอชที": "เครื่องดื่ม", "ซองขนม": "ฟิล์ม", "ถุงหิ้ว": "ฟิล์ม",
    "แก้วแตก": "ความปลอดภัย", "เปียก": "เปื้อน", "กระป๋อง": "อะลูมิเนียม เหล็ก", "ลัง": "กล่องกระดาษ",
}


def _expand(text: str) -> str:
    t = (text or "").lower()
    extra = [v for k, v in _SYN.items() if k in t]
    return t + " " + " ".join(extra) if extra else t


def _parse(path: Path, meta: dict) -> dict:
    raw = path.read_text(encoding="utf-8")
    body = raw
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) == 3:
            body = parts[2]
    body = body.strip()
    title = meta.get("title", path.stem)
    return {"id": path.stem, "title": title, "text": body, "source": meta.get("source", ""),
            "materials": set(meta.get("materials", [])), "g_title": _grams(title), "g_body": _grams(body)}


def _front_source(path: Path) -> str:
    for line in path.read_text(encoding="utf-8").splitlines()[:8]:
        if line.startswith("source:"):
            return line.split(":", 1)[1].strip()
    return ""


def _load() -> list[dict]:
    global _docs
    if _docs is not None:
        return _docs
    with _lock:
        if _docs is None:
            try:
                index = json.loads((DIR / "index.json").read_text(encoding="utf-8"))
            except Exception:
                index = []
            docs = []
            for m in index:
                p = DIR / m["file"]
                if p.exists():
                    meta = dict(m)
                    meta["source"] = m.get("source") or _front_source(p)
                    docs.append(_parse(p, meta))
            _docs = docs
    return _docs


def search(text: str, materials=(), k: int = 4) -> list[dict]:
    docs = _load()
    q = _grams(_expand(text))
    want = set(materials or [])
    scored = []
    for d in docs:
        score = len(q & d["g_title"]) * 3 + len(q & d["g_body"])
        if want and d["materials"] & want:
            # เอกสารเฉพาะวัสดุเดียวมาก่อนเอกสารที่ครอบหลายวัสดุ
            score += 100 + (20 if len(d["materials"]) == 1 else 0)
        if score > 0:
            scored.append((score, d))
    scored.sort(key=lambda x: -x[0])
    return [{"id": d["id"], "title": d["title"], "text": d["text"], "source": d["source"]} for _, d in scored[:k]]


def _rule(code: str) -> str:
    for d in _load():
        if d["materials"] == {code}:
            return d["text"]
    for d in _load():
        if code in d["materials"]:
            return d["text"]
    return ""


def material_context(materials=()) -> dict:
    rows = db.q("SELECT m.code, m.name_th, m.price_per_kg, m.accepted, m.factory, p.name AS partner "
                "FROM materials m LEFT JOIN partners p ON p.id=m.factory ORDER BY m.sort")
    want = set(materials or [])
    out = {}
    for r in rows:
        if want and r["code"] not in want:
            continue
        price = r["price_per_kg"]
        out[r["code"]] = {"name_th": r["name_th"], "price_per_kg": price, "accepted": bool(r["accepted"]),
                          "factory": r["factory"], "partner": r["partner"], "rule": _rule(r["code"])}
    return out


def selftest() -> None:
    hits = search("ขวดน้ำพลาสติกใส", ["PET"])
    assert hits and hits[0]["id"] == "pet", f"อันดับแรกไม่ใช่ pet: {[h['id'] for h in hits]}"
    assert any(h["id"] == "oil-bottle" for h in search("ขวดน้ำมันพืชมีคราบมัน")), "ไม่เจอเอกสารขวดน้ำมัน"
    assert search("แบตเตอรี่เก่า")[0]["id"] == "hazardous", "ไม่เจอเอกสารของอันตราย"
    ctx = material_context()
    for code in ("PET", "HDPE", "OTHER_PL", "CARDBOARD", "PAPER", "ALU", "STEEL", "GLASS", "REJECT"):
        assert code in ctx, f"ไม่มี material_context ของ {code}"
        assert ctx[code]["rule"], f"ไม่มี rule ของ {code}"
    n = 50
    t = time.perf_counter()
    for _ in range(n):
        search("ขวดน้ำพลาสติกใส", ["PET"])
    avg = (time.perf_counter() - t) * 1000 / n
    assert avg < 50, f"ช้าเกินไป {avg:.1f} ms"
    print(f"knowledge selftest ผ่าน (เฉลี่ย {avg:.2f} ms ต่อครั้ง)")
