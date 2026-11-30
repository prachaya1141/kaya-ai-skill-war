"""จำลองสถานะ "ระหว่างวัน" ของวันนี้ (ข้อมูลสาธิต · seed.reset เรียกหลังจัดเส้นทางวันนี้)

ต่อรถแต่ละคัน ตามลำดับจุดในแผน:
  ช่วงต้น = รับแล้วและส่งถึงปลายทางแล้ว (ใบส่งของ received เงินสด คู่ค้ายืนยันแล้ว)
  ถัดมา 1 จุด = รับแล้วยังอยู่บนรถ (ใบส่งของ open)
  2 จุดสุดท้าย = ยังรอรับ แล้วจัดเส้นทางใหม่
ใช้ฟังก์ชันจริงของ dropoff.py (sync/confirm/receive/partner_ack) ยอดเงินจึงคำนวณด้วยโค้ดตามราคาคู่ค้า
น้ำหนักจริงที่จำลอง = น้ำหนักประมาณของถุง (คำนวณจากจำนวนชิ้น × กก./ชิ้น) ไม่มีการสร้างผล AI ใด ๆ
ทุกแถวที่เกี่ยวข้องตั้ง is_demo=1 เพื่อให้หน้าจอติดป้าย "ข้อมูลสาธิต"
"""
import json
import logging
import time

from app.core import db, events
from app.domain import constants as C
from app.services import catalog, dropoff

log = logging.getLogger("khaya.demo_today")

PENDING_TAIL = 2   # จุดสุดท้ายที่ยังรอรับ
ON_VEHICLE = 1     # จุดที่รับแล้วยังอยู่บนรถ


def _ts(d, hm):
    return f"{d}T{hm or C.SHIFT_START}:00+07:00"


def _pick(rid, vid, d, eta, points_per_kg):
    """ตั้งคำขอเป็น picked ด้วยน้ำหนักประมาณของแต่ละถุง (ข้อมูลสาธิต)"""
    bags = db.q("SELECT id, est_kg FROM bags WHERE request_id=?", (rid,))
    total = round(sum(float(b["est_kg"] or 0) for b in bags), 3)
    points = C.money(total * points_per_kg)
    ts = _ts(d, eta)
    with db.tx() as c:
        cur = c.execute(
            "UPDATE requests SET status='picked', confirmed_at=?, confirm_dist_m=0, picked_at=?, actual_kg=?, points=?, "
            "driver_ack_vehicle=?, vehicle_id=?, is_demo=1 WHERE id=? AND status='pending'",
            (ts, ts, total, points, vid, vid, rid))
        if cur.rowcount != 1:
            return
        for b in bags:
            c.execute("UPDATE bags SET found=1, mismatch=0, actual_kg=? WHERE id=?", (round(float(b["est_kg"] or 0), 3), b["id"]))
        c.execute("UPDATE users SET points=IFNULL(points,0)+? WHERE id=(SELECT user_id FROM requests WHERE id=?)", (points, rid))


def _mark_demo(vid, d):
    db.run("UPDATE dropoffs SET is_demo=1 WHERE vehicle_id=? AND date=?", (vid, d))


def _deliver_all(vid, d, driver):
    """ส่งใบที่เปิดอยู่ทั้งหมดของรถ: ยืนยันจุด → ชั่ง (= น้ำหนักบนรถ) รับเงินสด → คู่ค้ายืนยันยอด"""
    ids = [o["id"] for o in db.q("SELECT id FROM dropoffs WHERE vehicle_id=? AND date=? AND status='open' ORDER BY id", (vid, d))]
    for did in ids:
        # อ่านรหัสสดทุกครั้ง และลองใหม่ 1 ครั้ง กันกรณีแผนเบื้องหลังเพิ่งปรับใบส่งของระหว่างจำลอง
        for attempt in (0, 1):
            o = db.one("SELECT id, code6, partner_id, status FROM dropoffs WHERE id=?", (did,))
            if not o or o["status"] != "open":
                break
            try:
                dropoff.confirm(driver, o["id"], o["code6"], simulated=True)
                break
            except Exception:
                if attempt:
                    log.warning("จำลองยืนยันใบส่งของ %s ไม่สำเร็จ ข้ามใบนี้", did)
                    o = None
                else:
                    time.sleep(0.3)
        if not o or o["status"] != "open":
            continue
        items = [{"material": i["material"], "weighed_kg": i["load_kg"]}
                 for i in db.q("SELECT material, load_kg FROM dropoff_items WHERE dropoff_id=?", (o["id"],))]
        dropoff.receive(driver, o["id"], items, "cash")
        partner = db.one("SELECT * FROM users WHERE role='partner' AND partner_id=? ORDER BY id LIMIT 1", (o["partner_id"],))
        if partner:
            dropoff.partner_ack(partner, o["id"])


def finish_today(plan) -> None:
    if not plan or not plan.get("routes"):
        return
    from app.services import dispatch
    d = str(plan["date"])
    ver = db.kv_get("data_version", 0)
    notif_before = (db.one("SELECT IFNULL(MAX(id),0) m FROM notifications") or {"m": 0})["m"]
    ppk = float(catalog.criteria().get("points_per_kg") or 10)
    for route in plan["routes"]:
        vid = route["vehicle_id"]
        stops = sorted(route.get("stops") or [], key=lambda s: s["seq"])
        n_done = len(stops) - PENDING_TAIL - ON_VEHICLE
        if n_done < 0:
            continue
        driver = db.one("SELECT * FROM users WHERE role='driver' AND vehicle_id=? ORDER BY id LIMIT 1", (vid,))
        if not driver:
            continue
        done, onboard = stops[:n_done], stops[n_done:n_done + ON_VEHICLE]
        for s in done:
            _pick(s["id"], vid, d, s.get("eta"), ppk)
        if done:
            dropoff.sync(vid, d)
            _mark_demo(vid, d)
            _deliver_all(vid, d, driver)
        for s in onboard:
            _pick(s["id"], vid, d, s.get("eta"), ppk)
        for s in stops[n_done + ON_VEHICLE:]:
            # คนขับรับทราบงานที่เหลือแล้ว (ข้อมูลสาธิต) แผนใหม่จึงคงจุดไว้ที่รถคันเดิม
            db.run("UPDATE requests SET vehicle_id=?, driver_ack_vehicle=?, is_demo=1 WHERE id=? AND status='pending'", (vid, vid, s["id"]))
        dropoff.sync(vid, d)
        _mark_demo(vid, d)
        if db.kv_get("data_version", 0) != ver:
            log.info("หยุดจำลองระหว่างวัน: มี reset ใหม่")
            return
    # แจ้งเตือนที่เกิดจากการจำลองไม่ใช่เหตุการณ์จริง ลบทิ้งไม่ให้รบกวนกระดิ่ง
    db.run("DELETE FROM notifications WHERE id>?", (notif_before,))
    dispatch.replan("demo_today", d, notify_drivers=False)
    events.publish("data_changed", {"what": "demo_today"})
