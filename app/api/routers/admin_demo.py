from fastapi import APIRouter

from app.api.deps import Admin
from app.services import demo

router = APIRouter()


@router.post("/api/admin/demo/prepare")
def prepare(user: Admin):
    """เตรียมเดโมทีละขั้น คืนรายการตรวจ ✓/✗ พร้อมวิธีแก้ (ใช้เวลาหลายวินาที กดซ้ำได้)"""
    return demo.prepare()
