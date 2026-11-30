from typing import Annotated

from fastapi import Depends, Header, Query

from app.core import db
from app.core.errors import AppError
from app.core.security import token_hash


def user_from_token(token: str | None) -> dict | None:
    if not token:
        return None
    return db.one(
        "SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=?",
        (token_hash(token),),
    )


def _current(authorization: str | None = Header(None), token: str | None = Query(None)) -> dict:
    """อ่านโทเคนจาก Authorization: Bearer หรือ ?token= (รูปและ SSE ส่ง header ไม่ได้)"""
    tok = None
    if authorization and authorization.lower().startswith("bearer "):
        tok = authorization[7:].strip()
    tok = tok or token
    u = user_from_token(tok)
    if not u:
        raise AppError(401, "ยังไม่ได้เข้าสู่ระบบ หรือเซสชันหมดอายุ กรุณาเข้าสู่ระบบใหม่")
    return u


def _role(*roles: str):
    def dep(u: dict = Depends(_current)) -> dict:
        if u["role"] not in roles:
            raise AppError(403, "บัญชีนี้ไม่มีสิทธิ์ใช้งานส่วนนี้ กรุณาเข้าสู่ระบบด้วยบัญชีที่ถูกต้อง")
        return u
    return dep


Anyone = Annotated[dict, Depends(_current)]
Member = Annotated[dict, Depends(_role("member"))]
Driver = Annotated[dict, Depends(_role("driver"))]
Admin = Annotated[dict, Depends(_role("admin"))]
Partner = Annotated[dict, Depends(_role("partner"))]


def public_user(u: dict) -> dict:
    return {k: v for k, v in u.items() if k != "pw_hash"}
