"""งานวิเคราะห์เบื้องหลัง + SSE · เก็บในหน่วยความจำ"""
import json
import threading
import time
import traceback
import uuid

from app.core import events

_JOBS: dict = {}
_LOCK = threading.Lock()
_TLS = threading.local()
_KEEP = 300


def _emit(job_id):
    j = _JOBS[job_id]
    ev = {"job": job_id, "status": j["status"], "step": j["step"], "progress": j["progress"],
          "result": j["result"] if j["status"] == "done" else None, "error": j["error"]}
    j["events"].append(ev)
    try:
        events.publish("ai_job", ev, user_ids=[j["user_id"]])
    except Exception:
        pass


def progress(step: str, pct: float, status: str = "running"):
    """เรียกจากใน fn เพื่อรายงานขั้น (classify/retrieve/generate)"""
    job_id = getattr(_TLS, "job", None)
    if not job_id:
        return
    with _LOCK:
        j = _JOBS[job_id]
        j.update(status=status, step=step, progress=pct)
        _emit(job_id)


def _run(job_id, fn, args):
    _TLS.job = job_id
    try:
        progress("queued", 0.05)
        result = fn(*args)
        with _LOCK:
            _JOBS[job_id].update(status="done", step="done", progress=1.0, result=result)
            _emit(job_id)
    except Exception as e:
        traceback.print_exc()
        with _LOCK:
            _JOBS[job_id].update(status="error", step="error", error=f"{type(e).__name__}: {e}")
            _emit(job_id)


def start(kind, fn, *args, user_id) -> str:
    job_id = uuid.uuid4().hex[:12]
    with _LOCK:
        if len(_JOBS) > _KEEP:
            for k in sorted(_JOBS, key=lambda k: _JOBS[k]["created"])[:50]:
                _JOBS.pop(k, None)
        _JOBS[job_id] = {"kind": kind, "user_id": user_id, "status": "received", "step": "received",
                         "progress": 0.0, "result": None, "error": None, "events": [], "created": time.time()}
        _emit(job_id)
    threading.Thread(target=_run, args=(job_id, fn, args), daemon=True).start()
    return job_id


def get(job_id):
    j = _JOBS.get(job_id)
    if not j:
        return None
    return {"status": j["status"], "step": j["step"], "progress": j["progress"], "result": j["result"],
            "error": j["error"], "user_id": j["user_id"], "kind": j["kind"]}


def sse(job_id):
    from fastapi.responses import StreamingResponse

    def gen():
        i, t0 = 0, time.time()
        while time.time() - t0 < 600:
            j = _JOBS.get(job_id)
            if not j:
                yield "event: error\ndata: {}\n\n"
                return
            while i < len(j["events"]):
                ev = j["events"][i]
                i += 1
                yield "data: " + json.dumps(ev, ensure_ascii=False) + "\n\n"
                if ev["status"] in ("done", "error"):
                    return
            time.sleep(0.2)

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
