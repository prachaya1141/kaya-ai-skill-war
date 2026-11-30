"""ข้อมูลอ้างอิงที่หลายส่วนใช้ร่วมกัน: วัสดุ ช่วงนัด วันที่ เกณฑ์ meta"""
import json
from datetime import timedelta

from app.core import clock, config, db
from app.domain import constants as C
from app.domain import sample_config as S


def materials() -> list[dict]:
    return [{**m, "accepted": bool(m["accepted"])} for m in db.q("SELECT * FROM materials ORDER BY sort, code")]


def criteria() -> dict:
    return {**S.DEFAULT_CRITERIA, **(db.kv_get("criteria", {}) or {})}


def partners() -> list[dict]:
    rows = db.q("SELECT id,kind,name,contact,phone,email,address,lat,lng,materials FROM partners ORDER BY id")
    for r in rows:
        r["materials"] = json.loads(r["materials"] or "[]")
    return rows


def dates() -> list[dict]:
    t = clock.today()
    now_hm = clock.now().strftime("%H:%M")
    out = []
    for i in range(C.PICKUP_DAYS_AHEAD + 1):
        d = t + timedelta(days=i)
        th = f"{clock.date_th(d)} {d.year + 543}"
        label = clock.date_label(d)
        past = [w["id"] for w in C.WINDOWS if w["end"] <= now_hm] if i == 0 else []
        out.append({"date": d.isoformat(), "label": f"{label} {th}" if label in ("วันนี้", "พรุ่งนี้") else f"{label} {d.year + 543}",
                    "date_th": th, "past_windows": past})
    return out


def meta() -> dict:
    return {
        "materials": materials(),
        "windows": C.WINDOWS,
        "dates": dates(),
        "today": clock.today().isoformat(),
        "depot": S.DEPOT,
        "partners": partners(),
        "criteria": criteria(),
        "pay_methods": C.PAY_METHODS,
        "ai_mode": config.ai_provider() or "auto",
    }
