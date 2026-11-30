from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.api.deps import Admin
from app.services import assisted_request as ar

router = APIRouter()


class ProposeIn(BaseModel):
    text: str
    member_id: int | None = None


class ItemIn(BaseModel):
    material: str
    count: int = 0


class BagIn(BaseModel):
    size: str = "M"
    items: list[ItemIn] = Field(default_factory=list)


class ConfirmIn(BaseModel):
    member_id: int | None = None
    pickup_date: str | None = None
    window_id: int | None = None
    address: str | None = None
    bags: list[BagIn] = Field(default_factory=list)
    note: str | None = None
    trace_id: str | None = None
    ai_mode: str | None = None


@router.get("/api/admin/assisted/members")
def assisted_members(user: Admin):
    return ar.members()


@router.post("/api/admin/assisted/propose")
def assisted_propose(body: ProposeIn, user: Admin):
    """เสนอคำขอจากคำพูด · ไม่สร้างคำขอ"""
    return ar.propose(body.text, body.member_id, user)


@router.post("/api/admin/assisted/confirm")
def assisted_confirm(body: ConfirmIn, user: Admin):
    """เจ้าหน้าที่ยืนยันแล้วจึงสร้างคำขอแทนสมาชิก"""
    return ar.confirm(body.model_dump(), user)
