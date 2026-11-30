from fastapi import APIRouter

from app.ai import settings, training
from app.api.deps import Admin, Anyone
from app.core import db
from app.core.errors import AppError

router = APIRouter()
_ORDER = {"classify": 0, "retrieve": 1, "generate": 2}


@router.get("/api/admin/ai-settings")
def get_settings(user: Admin):
    return settings.get()


@router.put("/api/admin/ai-settings")
def put_settings(body: dict, user: Admin):
    return settings.put(body)


def _steps(trace_id):
    rows = db.q("SELECT id, created_at, provider, model, task, duration_ms, queue_ms, prompt_tokens, completion_tokens, ok, "
                "error, user_id, step, summary FROM ai_calls WHERE trace_id=? ORDER BY id", (trace_id,))
    return sorted(rows, key=lambda r: (r["created_at"], _ORDER.get(r["step"], 9), r["id"]))


@router.get("/api/ai/traces/{trace_id}")
def trace(trace_id: str, user: Anyone):
    rows = _steps(trace_id)
    if not rows or (user["role"] != "admin" and rows[0]["user_id"] != user["id"]):
        raise AppError(404, "ไม่พบบันทึกการทำงานของ AI นี้ หรือไม่มีสิทธิ์ดู")
    return {"trace_id": trace_id, "user_id": rows[0]["user_id"], "created_at": rows[0]["created_at"],
            "steps": [{**r, "ok": bool(r["ok"])} for r in rows]}


@router.get("/api/admin/ai/traces")
def traces(user: Admin):
    heads = db.q("SELECT trace_id, MIN(id) AS first_id FROM ai_calls WHERE trace_id IS NOT NULL AND trace_id!='' "
                 "GROUP BY trace_id ORDER BY first_id DESC LIMIT 30")
    out = []
    for h in heads:
        s = _steps(h["trace_id"])
        out.append({"trace_id": h["trace_id"], "created_at": s[0]["created_at"], "user_id": s[0]["user_id"],
                    "total_ms": sum(r["duration_ms"] or 0 for r in s), "ok": all(r["ok"] for r in s),
                    "steps": [{**r, "ok": bool(r["ok"])} for r in s]})
    return out


@router.get("/api/admin/training")
def training_list(user: Admin):
    return {"summary": training.summary(), "items": training.list_samples(), "settings": settings.get()}


@router.post("/api/admin/training/{sample_id}")
def training_set(sample_id: int, body: dict, user: Admin):
    row = db.one("SELECT id, verified FROM training_samples WHERE id=?", (sample_id,))
    if not row:
        raise AppError(404, "ไม่พบตัวอย่างนี้ รีเฟรชหน้าแล้วลองใหม่")
    use = bool(body.get("approved"))
    if use and not row["verified"]:
        raise AppError(422, "ตัวอย่างนี้ยังไม่ผ่านการตรวจรับของจริงโดยคนขับ จึงยังใช้สอน AI ไม่ได้")
    db.run("UPDATE training_samples SET approved=? WHERE id=?", (1 if use else 0, sample_id))
    return next(x for x in training.list_samples(500) if x["id"] == sample_id)
