from fastapi import APIRouter, File, Response, UploadFile

from app.ai import jobs, pipeline, provider, training
from app.api.deps import Anyone, Member
from app.core import bg, db
from app.core.errors import AppError
from app.services import photos

router = APIRouter()
MAX_FILES = 8
bg.spawn(provider.warm)  # อุ่นโมเดลตอนแอปเริ่ม


def _run(photo_ids, user_id):
    outs = []
    for i, pid in enumerate(photo_ids):
        outs.append(pipeline.run_intake(pid, user_id))
    res = dict(outs[0])
    if len(outs) > 1:  # หลายรูป: รวมถุงทุกรูป ติดเลขรูปไว้ที่ถุง
        bags = []
        for o in outs:
            for b in o["bags"]:
                bags.append({**b, "letter": chr(65 + len(bags)), "photo_id": o["photo_id"]})
        res["bags"] = bags
        res["guidance"] = {**outs[0]["guidance"], "items": [x for o in outs for x in o["guidance"]["items"]]}
        res["traces"] = [o["trace_id"] for o in outs]
        if any(o["mode"] == "manual" for o in outs):
            res["mode"] = "manual"
    else:
        for b in res["bags"]:
            b["photo_id"] = res["photo_id"]
    res["photo_ids"] = list(photo_ids)
    return res


@router.post("/api/analyze")
async def analyze(user: Member, files: list[UploadFile] = File(...)):
    if not files or len(files) > MAX_FILES:
        raise AppError(400, f"แนบรูปได้ 1–{MAX_FILES} รูปต่อครั้ง")
    ids = [photos.save_upload(user["id"], await f.read()) for f in files]
    job = jobs.start("intake", _run, ids, user["id"], user_id=user["id"])
    return {"job": job, "photo_ids": ids}


def _own_job(job_id, user):
    j = jobs.get(job_id)
    if not j or (j["user_id"] != user["id"] and user["role"] != "admin"):
        raise AppError(404, "ไม่พบงานวิเคราะห์นี้ ลองแนบรูปใหม่อีกครั้ง")
    return j


@router.get("/api/analyze/{job_id}")
def analyze_status(job_id: str, user: Anyone):
    j = _own_job(job_id, user)
    return {k: j[k] for k in ("status", "step", "progress", "result", "error")}


@router.get("/api/analyze/{job_id}/events")
def analyze_events(job_id: str, user: Anyone):
    _own_job(job_id, user)
    return jobs.sse(job_id)


@router.get("/api/ai/status")
def ai_status(user: Anyone):
    s = provider.status()
    return {k: s[k] for k in ("provider", "model", "ok", "problem", "fix", "reachable", "has_model", "warn_local")} | {"settings": s["settings"], "examples": training.summary()["approved"]}


@router.get("/api/photos/{photo_id}.jpg")
def photo(photo_id: int, user: Anyone, thumb: int = 0):
    row = db.one("SELECT user_id, thumb, image FROM photos WHERE id=?", (photo_id,))
    if not row or (row["user_id"] != user["id"] and user["role"] not in ("admin", "driver")):
        raise AppError(404, "ไม่พบรูปนี้ หรือไม่มีสิทธิ์ดู")
    data = row["thumb"] if thumb else (row["image"] or row["thumb"])
    return Response(data, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})
