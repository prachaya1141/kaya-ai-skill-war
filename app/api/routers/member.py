from fastapi import APIRouter
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.api.deps import Anyone, Member
from app.services import pickup_request as pr

router = APIRouter()


class ItemIn(BaseModel):
    material: str
    count: int = 0


class BagIn(BaseModel):
    letter: str | None = None
    name: str | None = None
    photo_id: int | None = None
    box: dict | None = None
    container_type: str | None = None
    size: str = "M"
    mixed: bool | None = None
    count_mode: str | None = None
    visibility: str | None = None
    ai_items: list[ItemIn] | None = None  # จำนวนที่ AI นับ (เก็บคู่กับ items ที่สมาชิกยืนยัน)
    items: list[ItemIn] = Field(default_factory=list)


class RequestIn(BaseModel):
    pickup_date: str | None = None
    window_id: int | str | None = None
    lat: float | None = None
    lng: float | None = None
    address: str | None = None
    bags: list[BagIn]
    allow_training: bool = False
    photo_ids: list[int] = Field(default_factory=list)
    ai_mode: str | None = None  # ai | ai_local | mock | manual (จากผลวิเคราะห์)
    trace_id: str | None = None
    note: str | None = None


@router.post("/api/requests")
def create_request(body: RequestIn, user: Member):
    return pr.create(user, body.model_dump())


@router.get("/api/my/requests")
def my_requests(user: Member):
    return pr.list_mine(user["id"])


@router.get("/api/requests/{rid}")
def get_request(rid: int, user: Anyone):
    return pr.detail(user, rid)


@router.get("/api/requests/{rid}/qr.svg")
def request_qr(rid: int, user: Anyone):
    return Response(pr.qr_svg(user, rid), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})
