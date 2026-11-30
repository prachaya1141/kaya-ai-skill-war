from fastapi import APIRouter
from pydantic import BaseModel

from app.api.deps import Driver
from app.services import driver as svc

router = APIRouter()


class ConfirmIn(BaseModel):
    code: str = ""
    lat: float | None = None
    lng: float | None = None
    simulated_position: str | None = None


class BagIn(BaseModel):
    id: int
    found: bool = True
    mismatch: bool = False
    actual_kg: float | None = None


class PickupIn(BaseModel):
    bags: list[BagIn] = []
    actual_kg: float | None = None


@router.get("/api/driver/route")
def route(user: Driver, date: str | None = None):
    return svc.route(user, date)


@router.get("/api/driver/stops/{rid}")
def stop(rid: int, user: Driver):
    return svc.stop_detail(user, rid)


@router.post("/api/driver/stops/{rid}/confirm")
def confirm(rid: int, body: ConfirmIn, user: Driver):
    return svc.confirm(user, rid, body.code, body.lat, body.lng, body.simulated_position)


@router.post("/api/driver/stops/{rid}/pickup")
def pickup(rid: int, body: PickupIn, user: Driver):
    return svc.pickup(user, rid, [b.model_dump() for b in body.bags], body.actual_kg)


@router.post("/api/driver/stops/{rid}/ack")
def ack(rid: int, user: Driver):
    return svc.ack(user, rid)


@router.post("/api/driver/ack")
def ack_all(user: Driver, date: str | None = None):
    return svc.ack_all(user, date)
