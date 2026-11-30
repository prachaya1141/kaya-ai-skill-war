import asyncio

from fastapi import APIRouter, Header, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.api.deps import Anyone, public_user, user_from_token
from app.core import clock, config, db, events
from app.core.errors import AppError
from app.core.security import new_token, token_hash, verify_pw
from app.services import catalog

router = APIRouter()


class LoginIn(BaseModel):
    username: str
    password: str


class QuickIn(BaseModel):
    username: str


class ReadIn(BaseModel):
    ids: list[int] | None = None
    all: bool = False
    request_id: int | None = None


def _session(user: dict) -> dict:
    token, th = new_token()
    db.run("INSERT INTO sessions(token_hash,user_id,created_at) VALUES(?,?,?)",
           (th, user["id"], clock.now().isoformat(timespec="seconds")))
    return {"token": token, "user": public_user(user)}


@router.post("/api/login")
def login(body: LoginIn):
    u = db.one("SELECT * FROM users WHERE username=?", (body.username.strip(),))
    if not u or not verify_pw(body.password, u["pw_hash"]):
        raise AppError(401, "ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง ลองใหม่อีกครั้ง (บัญชีตัวอย่างใช้รหัส demo1234)")
    return _session(u)


@router.post("/api/login/quick")
def login_quick(body: QuickIn):
    if config.env("QUICK_LOGIN", "0") != "1":
        raise AppError(403, "ปิดการเข้าสู่ระบบด่วนอยู่ ตั้ง QUICK_LOGIN=1 ในไฟล์ .env หรือเข้าสู่ระบบด้วยรหัสผ่าน")
    u = db.one("SELECT * FROM users WHERE username=?", (body.username.strip(),))
    if not u:
        raise AppError(404, "ไม่พบบัญชีนี้ ตรวจชื่อผู้ใช้อีกครั้ง")
    return _session(u)


@router.post("/api/logout")
def logout(user: Anyone, authorization: str | None = Header(None), token: str | None = Query(None)):
    tok = authorization[7:].strip() if authorization and authorization.lower().startswith("bearer ") else token
    if tok:
        db.run("DELETE FROM sessions WHERE token_hash=?", (token_hash(tok),))
    return {"ok": True}


@router.get("/api/me")
def me(user: Anyone):
    return public_user(user)


@router.get("/api/meta")
def meta():
    return catalog.meta()


@router.get("/api/version")
def version():
    return {"version": "0.1.0", "data_version": db.kv_get("data_version", 0)}


@router.get("/api/events")
async def sse(token: str = Query("")):
    user = user_from_token(token)
    if not user:
        raise AppError(401, "ยังไม่ได้เข้าสู่ระบบ ส่งโทเคนด้วย ?token=")
    q = events.subscribe(user["id"])

    async def gen():
        try:
            yield "retry: 3000\n\n"
            yield events.format_sse({"event": "hello", "data": {"user_id": user["id"]}})
            while True:
                try:
                    msg = await asyncio.wait_for(q.get(), timeout=15)
                    yield events.format_sse(msg)
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
        finally:
            events.unsubscribe(q)

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@router.get("/api/notifications")
def notifications(user: Anyone, limit: int = 50):
    items = db.q("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT ?", (user["id"], max(1, min(limit, 200))))
    unread = db.one("SELECT COUNT(*) AS n FROM notifications WHERE user_id=? AND read_at IS NULL", (user["id"],))["n"]
    return {"items": items, "unread": unread}


@router.post("/api/notifications/read")
def notifications_read(body: ReadIn, user: Anyone):
    now = clock.now().isoformat(timespec="seconds")
    if body.all:
        db.run("UPDATE notifications SET read_at=? WHERE user_id=? AND read_at IS NULL", (now, user["id"]))
    else:
        if body.ids:
            db.run(f"UPDATE notifications SET read_at=? WHERE user_id=? AND read_at IS NULL AND id IN ({','.join('?' * len(body.ids))})",
                   (now, user["id"], *body.ids))
        if body.request_id is not None:
            db.run("UPDATE notifications SET read_at=? WHERE user_id=? AND read_at IS NULL AND request_id=?",
                   (now, user["id"], body.request_id))
    unread = db.one("SELECT COUNT(*) AS n FROM notifications WHERE user_id=? AND read_at IS NULL", (user["id"],))["n"]
    return {"ok": True, "unread": unread}
