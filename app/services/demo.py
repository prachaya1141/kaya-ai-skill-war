"""ปุ่มเตรียมเดโม: ทำทีละขั้นและรายงานผลทุกขั้น (✓/✗ + วิธีแก้ภาษาไทย) กดซ้ำได้

ขั้น: รีเซ็ตข้อมูลตัวอย่าง → ตรวจ AI จริง + อุ่นโมเดล 1 ครั้ง → ตรวจแผนวันนี้ → ตรวจบัญชีเดโม → ตรวจการเงินวันนี้
ไม่สร้างผล AI ใด ๆ: การอุ่นโมเดลเป็นการเรียกจริง 1 ครั้ง (บันทึกใน ai_calls ตามปกติ) ผลที่ได้ไม่ถูกนำไปใช้
"""
import threading
import time

from pydantic import BaseModel

from app.core import clock, config, db
from app.core.errors import AppError
from app.core.security import verify_pw
from app.domain import sample_config as S

_RUNNING = threading.Lock()

ACCOUNTS = [
    ("admin", "admin", "ผู้ดูแล", "/admin/dispatch"),
    ("member01", "member", "สมาชิก", "/member"),
    ("driver1", "driver", "คนขับรถคันที่ 1", "/driver"),
    ("driver2", "driver", "คนขับรถคันที่ 2", "/driver"),
    ("partner1", "partner", "คู่ค้า (โรงงาน)", "/partner"),
]


class Warmup(BaseModel):
    reply: str


def _step(key, label, fn):
    t0 = time.time()
    try:
        ok, detail, fix = fn()
    except AppError as e:
        ok, detail, fix = False, e.message if hasattr(e, "message") else str(e), "ลองกดเตรียมเดโมอีกครั้ง ถ้ายังไม่ผ่านให้ดู log ของแอป"
    except Exception as e:  # รายงานเป็นขั้นที่ไม่ผ่าน ไม่ให้ทั้งปุ่มล้ม
        ok, detail, fix = False, f"เกิดข้อผิดพลาด: {type(e).__name__}", "ดู docker compose logs app แล้วกดเตรียมเดโมอีกครั้ง"
    return {"key": key, "label": label, "ok": bool(ok), "detail": detail, "fix": "" if ok else fix,
            "ms": int((time.time() - t0) * 1000)}


def _reset():
    from app.services import seed
    r = seed.reset()
    if not r.get("planned"):
        return False, "รีเซ็ตแล้วแต่จัดเส้นทางวันนี้ไม่สำเร็จ", "กด “จัดเส้นทางใหม่” ในหน้าจัดรถ หรือกดเตรียมเดโมอีกครั้ง"
    n = db.one("SELECT COUNT(*) n FROM requests WHERE date=?", (str(clock.today()),))["n"]
    return True, f"สร้างข้อมูลตัวอย่างใหม่แล้ว คำขอวันนี้ {n} รายการ (ข้อมูลสาธิต)", ""


def _ai():
    from app.ai import provider
    st = provider.status()
    prov = st.get("provider")
    if prov == "mock":
        return False, "AI_PROVIDER=mock เป็นผลจำลองสำหรับสคริปต์ทดสอบเท่านั้น ห้ามใช้เดโม", \
            "แก้ไฟล์ .env ให้ AI_PROVIDER ว่าง (เลือกเอง) หรือ ollama/claude แล้วบันทึก ระบบอ่านใหม่เอง"
    if prov == "off":
        return False, "ปิด AI อยู่ในหน้าตั้งค่า AI", "เปิด AI ในหน้า AI ของผู้ดูแล (/admin/training)"
    if prov not in ("ollama", "claude") or not st.get("ok"):
        return False, st.get("problem") or "ไม่มี AI ที่ใช้ได้ ระบบจะตกไปโหมดกรอกเอง", \
            st.get("fix") or "เปิด Ollama บนเครื่อง หรือใส่ ANTHROPIC_API_KEY ในไฟล์ .env"
    r = provider.call("warmup", Warmup, "ตอบเป็น JSON ตาม schema เท่านั้น", 'ตอบ {"reply": "พร้อม"}')
    name = "AI ในเครื่อง (Ollama)" if prov == "ollama" else "Claude"
    if not r.get("ok"):
        return False, f"{name} {r.get('model')} ตอบไม่สำเร็จตอนอุ่นโมเดล: {r.get('error') or '-'}", \
            "ตรวจว่า Ollama เปิดอยู่และมีโมเดล หรือคีย์ Claude ถูกต้อง แล้วกดเตรียมเดโมอีกครั้ง"
    return True, f"{name} · {r.get('model')} พร้อม อุ่นโมเดลใช้เวลา {r.get('ms', 0) / 1000:.1f} วินาที", ""


def _plan():
    from app.services import dispatch
    p = dispatch.latest_plan(clock.today())
    if not p:
        return False, "ยังไม่มีแผนของวันนี้", "กด “จัดเส้นทางใหม่” ในหน้าจัดรถ แล้วกดเตรียมเดโมอีกครั้ง"
    routes = [r for r in p.get("routes", []) if r.get("stops")]
    stops = sum(len(r["stops"]) for r in routes)
    chk = p.get("checks") or {}
    if not routes:
        return False, "แผนวันนี้ไม่มีเส้นทางที่มีจุดรอรับ", "ตรวจว่ารถเปิดใช้งานอยู่ในหน้าจัดรถ แล้วกดเตรียมเดโมอีกครั้ง"
    if not chk.get("ok", False):
        probs = "; ".join(chk.get("problems") or [])[:200]
        return False, f"การ์ดตรวจแผนไม่ผ่าน: {probs or '-'}", "กด “จัดเส้นทางใหม่” ในหน้าจัดรถ ถ้ายังไม่ผ่านให้เปิดรถเพิ่ม"
    dropped = len(p.get("dropped") or [])
    extra = f" จัดไม่ลง {dropped} จุด" if dropped else ""
    return True, f"แผนวันนี้ {len(routes)} เส้นทาง {stops} จุดรอรับ การ์ดตรวจแผนผ่าน{extra}", ""


def _accounts():
    bad = []
    for uname, role, _label, _path in ACCOUNTS:
        u = db.one("SELECT role, pw_hash FROM users WHERE username=?", (uname,))
        if not u or u["role"] != role or not verify_pw(S.DEMO_PASSWORD, u["pw_hash"]):
            bad.append(uname)
    if bad:
        return False, "บัญชีเดโมเข้าไม่ได้: " + ", ".join(bad), "กดเตรียมเดโมอีกครั้งเพื่อสร้างบัญชีตัวอย่างใหม่"
    names = ", ".join(a[0] for a in ACCOUNTS)
    if config.env("QUICK_LOGIN", "0") != "1":
        return False, f"บัญชีเดโมครบ ({names}) แต่ปิดการเข้าด่วน ลิงก์ ?as= ใช้ไม่ได้", \
            "ตั้ง QUICK_LOGIN=1 ในไฟล์ .env แล้วบันทึก หรือเข้าด้วยรหัสผ่าน demo1234"
    return True, f"บัญชีเดโมทุกบทบาทเข้าได้ ({names}) รหัสผ่าน {S.DEMO_PASSWORD}", ""


def _finance():
    from app.services import dropoff
    f = dropoff.finance(clock.today())
    if not f.get("received"):
        return False, "การเงินวันนี้ยังไม่มียอดรับ", "กดเตรียมเดโมอีกครั้ง (ขั้นรีเซ็ตจะจำลองการส่งโรงงานช่วงเช้า)"
    return True, (f"รับแล้ว {f['received']:,.2f} บาท จาก {f.get('received_count', 0)} ใบส่งของ "
                  f"ส่วนต่าง {f.get('margin', 0):,.2f} บาท ของบนรถ {f.get('on_vehicle_kg', 0):g} กก. (ข้อมูลสาธิต)"), ""


STEPS = [
    ("reset", "รีเซ็ตข้อมูลตัวอย่าง", _reset),
    ("ai", "ตรวจ AI จริงและอุ่นโมเดล", _ai),
    ("plan", "ตรวจแผนเส้นทางวันนี้", _plan),
    ("accounts", "ตรวจบัญชีเดโมทุกบทบาท", _accounts),
    ("finance", "ตรวจการเงินวันนี้", _finance),
]


def prepare() -> dict:
    if not _RUNNING.acquire(blocking=False):
        raise AppError(409, "กำลังเตรียมเดโมอยู่ รอสักครู่แล้วกดอีกครั้ง")
    try:
        t0 = time.time()
        steps = [_step(k, label, fn) for k, label, fn in STEPS]
        links = [{"username": u, "role": role, "label": label, "url": f"{path}?as={u}"} for u, role, label, path in ACCOUNTS]
        return {"ok": all(s["ok"] for s in steps), "steps": steps, "links": links,
                "date": str(clock.today()), "ms": int((time.time() - t0) * 1000)}
    finally:
        _RUNNING.release()
