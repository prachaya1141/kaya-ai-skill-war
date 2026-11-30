from fastapi import APIRouter, Response
from pydantic import BaseModel

from app.api.deps import Admin, Driver, Partner
from app.services import dropoff as svc

router = APIRouter()


class ConfirmIn(BaseModel):
    code: str = ""
    lat: float | None = None
    lng: float | None = None
    simulated_position: bool = False


class WeighItem(BaseModel):
    material: str
    weighed_kg: float


class ReceiveIn(BaseModel):
    items: list[WeighItem]
    pay_method: str
    pay_ref: str = ""


class DeliverIn(BaseModel):
    date: str | None = None


@router.get("/api/driver/dropoffs")
def driver_dropoffs(user: Driver, date: str | None = None):
    return svc.driver_list(user, date)


@router.get("/api/driver/dropoffs/{dropoff_id}")
def driver_dropoff(dropoff_id: int, user: Driver):
    return svc.driver_detail(user, dropoff_id)


@router.post("/api/driver/dropoffs/{dropoff_id}/confirm")
def driver_confirm(dropoff_id: int, body: ConfirmIn, user: Driver):
    return svc.confirm(user, dropoff_id, body.code, body.lat, body.lng, body.simulated_position)


@router.post("/api/driver/dropoffs/{dropoff_id}/receive")
def driver_receive(dropoff_id: int, body: ReceiveIn, user: Driver):
    return svc.receive(user, dropoff_id, [i.model_dump() for i in body.items], body.pay_method, body.pay_ref)


@router.post("/api/driver/deliver")
def driver_deliver(user: Driver, body: DeliverIn | None = None):
    return svc.deliver(user, body.date if body else None)


@router.get("/api/partner/me")
def partner_me(user: Partner, date: str | None = None):
    return svc.partner_me(user, date)


@router.get("/api/partner/dropoffs/{dropoff_id}/qr.svg")
def partner_qr(dropoff_id: int, user: Partner):
    return Response(svc.partner_qr(user, dropoff_id), media_type="image/svg+xml")


@router.post("/api/partner/dropoffs/{dropoff_id}/ack")
def partner_ack(dropoff_id: int, user: Partner):
    return svc.partner_ack(user, dropoff_id)


@router.get("/api/admin/finance")
def admin_finance(user: Admin, date: str | None = None):
    return svc.finance(date)
