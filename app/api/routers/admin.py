from datetime import date as _date

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.deps import Admin
from app.core import clock, db, events
from app.core.errors import AppError
from app.ai import command
from app.services import dashboard, dispatch, seed

router = APIRouter()


def _d(date):
    if not date:
        return str(clock.today())
    try:
        return _date.fromisoformat(date).isoformat()
    except ValueError:
        raise AppError(400, "รูปแบบวันที่ไม่ถูกต้อง ใช้ปี-เดือน-วัน เช่น 2026-11-30")


@router.post("/api/admin/reset")
def reset(user: Admin):
    """รีเซ็ตข้อมูลตัวอย่างทั้งหมด (เพิ่ม kv data_version) แล้วจัดเส้นทางวันนี้ใหม่ ใช้เวลาหลายวินาที"""
    return {"ok": True, **seed.reset()}


@router.get("/api/admin/dashboard")
def get_dashboard(user: Admin, date: str | None = None):
    return dashboard.load(_d(date))


@router.post("/api/admin/replan")
def replan(user: Admin, date: str | None = None):
    d = _d(date)
    dispatch.replan("ผู้ดูแลสั่งจัดเส้นทางใหม่", d)
    return dashboard.load(d)


class VehiclePatch(BaseModel):
    active: bool
    reason: str = ""


@router.post("/api/admin/vehicles/{vehicle_id}")
def vehicle(vehicle_id: int, body: VehiclePatch, user: Admin, date: str | None = None):
    v = dashboard.set_vehicle(vehicle_id, body.active, body.reason)
    d = _d(date)
    why = f"{'เปิด' if body.active else 'ปิด'}รถ {v['name']}" + (f" ({body.reason})" if body.reason and not body.active else "")
    dispatch.replan(why, d)
    events.publish("data_changed", {"what": "vehicles"})
    return {"ok": True, "vehicle": v, "dashboard": dashboard.load(d)}


class CommandIn(BaseModel):
    text: str
    date: str | None = None


@router.post("/api/admin/command")
def propose(body: CommandIn, user: Admin):
    """เสนอคำสั่งเท่านั้น ยังไม่เปลี่ยนอะไร รอผู้ดูแลกดยืนยัน"""
    text = (body.text or "").strip()
    if not text:
        raise AppError(400, "พิมพ์คำสั่งก่อน เช่น \"รถคันที่ 2 เสีย\"")
    return command.run_command(text, _d(body.date), user["id"])


class ConfirmIn(BaseModel):
    action: str
    vehicle_id: int | None = None
    reason: str = ""
    text: str = ""
    mode: str = "rules"
    date: str | None = None
    trace_id: str | None = None


@router.post("/api/admin/command/confirm")
def confirm(body: ConfirmIn, user: Admin):
    d = _d(body.date)
    if body.action == "deactivate_vehicle" and body.vehicle_id:
        dashboard.set_vehicle(body.vehicle_id, False, body.reason)
        dispatch.replan(f"คำสั่งผู้จัดรถ: {body.reason}", d)
    elif body.action == "activate_vehicle" and body.vehicle_id:
        dashboard.set_vehicle(body.vehicle_id, True)
        dispatch.replan(f"คำสั่งผู้จัดรถ: {body.reason}", d)
    elif body.action == "replan":
        dispatch.replan(f"คำสั่งผู้จัดรถ: {body.reason}", d)
    else:
        raise AppError(400, "คำสั่งนี้ระบบยังไม่เข้าใจ ลองพิมพ์ใหม่ เช่น \"รถคันที่ 2 เสีย\"")
    db.run("INSERT INTO commands(created_at,user_id,text,parsed,mode,reply) VALUES(?,?,?,?,?,?)",
           (clock.now().isoformat(), user["id"], body.text, body.action, body.mode, body.reason))
    events.publish("data_changed", {"what": "vehicles"})
    return {"ok": True, "dashboard": dashboard.load(d)}
