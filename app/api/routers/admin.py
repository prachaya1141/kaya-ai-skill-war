from fastapi import APIRouter

from app.api.deps import Admin
from app.services import seed

router = APIRouter()

# W1 มีเฉพาะ reset · เส้นทางอื่นของ admin.py (dashboard, replan, vehicles, command) เจ้าของเติมในรอบถัดไป


@router.post("/api/admin/reset")
def reset(user: Admin):
    """รีเซ็ตข้อมูลตัวอย่างทั้งหมด (เพิ่ม kv data_version) แล้วจัดเส้นทางวันนี้ใหม่ ใช้เวลาหลายวินาที"""
    return {"ok": True, **seed.reset()}
