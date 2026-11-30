"""บันทึกรูปที่อัปโหลด: ย่อด้านยาว ≤ AI_IMAGE_MAX_SIDE (1024) และเก็บรูปย่อ 360px"""
import io

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core import clock, db
from app.core.config import env
from app.core.errors import AppError

MAX_BYTES = 15 * 1024 * 1024


def _jpeg(im: Image.Image, side: int, quality: int) -> bytes:
    im = im.copy()
    im.thumbnail((side, side))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=quality)
    return buf.getvalue()


def save_upload(user_id, data: bytes) -> int:
    if not data or len(data) > MAX_BYTES:
        raise AppError(400, "รูปว่างหรือใหญ่เกิน 15 MB กรุณาเลือกรูปใหม่")
    try:
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")
    except (UnidentifiedImageError, OSError):
        raise AppError(400, "อ่านไฟล์รูปไม่ได้ กรุณาใช้ไฟล์ JPG หรือ PNG")
    try:
        side = int(env("AI_IMAGE_MAX_SIDE", "1024") or 1024)
    except ValueError:
        side = 1024
    return db.run("INSERT INTO photos(user_id, created_at, thumb, image) VALUES(?,?,?,?)",
                  (user_id, clock.now().isoformat(timespec="seconds"), _jpeg(im, 360, 80), _jpeg(im, side, 88)))
