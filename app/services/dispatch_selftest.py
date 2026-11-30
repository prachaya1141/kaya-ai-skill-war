"""ทดสอบ dispatch กับฐานข้อมูลจริง (รีเซ็ตข้อมูลตัวอย่าง!) รัน:
docker compose exec app python -m app.services.dispatch_selftest
"""
import sys
import threading
import time
from datetime import timedelta

from app.core import clock, db
from app.services import dispatch, seed

fails = 0


def ok(c, msg):
    global fails
    print(("ผ่าน " if c else "ไม่ผ่าน ") + msg)
    if not c:
        fails += 1


def stop_ids(plan):
    return sorted(s["id"] for r in plan["routes"] for s in r["stops"])


def main():
    db.init()
    today = str(clock.today())
    tomorrow = str(clock.today() + timedelta(days=1))

    # 1) รีเซ็ต แล้ววันนี้เป็น "ระหว่างวัน": คำขอ 20 รายการ เหลือจุดรอรับ (pending/confirmed) จัดด้วยรถ 2 คัน
    seed.reset()
    n_today = db.one("SELECT COUNT(*) AS n FROM requests WHERE date=?", (today,))["n"]
    n_open = db.one("SELECT COUNT(*) AS n FROM requests WHERE date=? AND status IN ('pending','confirmed')", (today,))["n"]
    plan = dispatch.latest_plan(today)
    ok(plan is not None, "reset แล้วมีแผนของวันนี้")
    ok(n_today == 20, f"คำขอวันนี้ 20 รายการ (ได้ {n_today})")
    ok(plan and len(stop_ids(plan)) == n_open and not plan["dropped"], f"แผนวันนี้รับครบจุดรอรับ {n_open} จุด ไม่มี dropped")
    ok(plan and sum(1 for r in plan["routes"] if r["stops"]) == 2, "ใช้รถ 2 คัน")
    ok(plan and plan["checks"]["ok"], f"ตรวจซ้ำผ่าน {plan['checks']['problems'] if plan else ''}")
    ok(plan and plan["date"] == today, "แผนระบุวันที่")
    unassigned = db.one("SELECT COUNT(*) AS n FROM requests WHERE date=? AND status IN ('pending','confirmed') AND vehicle_id IS NULL", (today,))["n"]
    ok(unassigned == 0, "requests.vehicle_id ของจุดรอรับถูกอัปเดตครบ")
    ok(db.one("SELECT COUNT(*) AS n FROM requests WHERE date=? AND status IN ('pending','confirmed') AND (seq IS NULL OR eta_min IS NULL)", (today,))["n"] == 0,
       "requests.seq/eta_min ของจุดรอรับถูกอัปเดต")

    # 2) ปิดรถ 1 คัน -> มี dropped (ใช้พรุ่งนี้ ซึ่งไม่มีสถานะระหว่างวัน เพิ่มคำขอสำเนาของตัวเองให้เกินความจุรถ 1 คัน)
    base = db.q("SELECT * FROM requests WHERE date=? AND status='pending'", (tomorrow,))
    extra = []
    for r in base:
        c = {k: v for k, v in r.items() if k not in ("id", "vehicle_id", "seq", "eta_min")}
        c["note"] = "selftest"
        ks = list(c)
        extra.append(db.run(f"INSERT INTO requests ({','.join(ks)}) VALUES ({','.join('?' * len(ks))})", tuple(c[k] for k in ks)))
    n_tm0 = db.one("SELECT COUNT(*) AS n FROM requests WHERE date=?", (tomorrow,))["n"]
    db.run("UPDATE vehicles SET active=0 WHERE id=2")
    p1 = dispatch.replan("selftest", tomorrow, notify_drivers=False)
    ok(p1 is not None and len(p1["dropped"]) > 0, f"ปิดรถ 1 คัน มี dropped ({len(p1['dropped']) if p1 else '-'})")
    ok(p1 is not None and len(stop_ids(p1)) + len(p1["dropped"]) == n_tm0, f"จุดที่จัด + dropped = {n_tm0}")
    ok(p1 is not None and sum(1 for r in p1["routes"] if r["stops"]) == 1, "เหลือรถ 1 คันที่วิ่ง")
    db.run("UPDATE vehicles SET active=1 WHERE id=2")

    # 3) แผนพรุ่งนี้แยกจากวันนี้
    pt = dispatch.replan("selftest", tomorrow, notify_drivers=False)
    n_tm = db.one("SELECT COUNT(*) AS n FROM requests WHERE date=?", (tomorrow,))["n"]
    pn = dispatch.latest_plan(today)
    ok(pt is not None and pt["date"] == tomorrow, "แผนพรุ่งนี้บันทึกเป็นวันของตัวเอง")
    ok(pt is not None and len(stop_ids(pt)) + len(pt["dropped"]) == n_tm, f"แผนพรุ่งนี้มี {n_tm} จุดของพรุ่งนี้")
    ok(pt is not None and not set(stop_ids(pt)) & set(stop_ids(pn)), "จุดของพรุ่งนี้ไม่ปนกับวันนี้")
    ok(dispatch.latest_plan(today)["date"] == today, "latest_plan(วันนี้) ไม่ถูกแผนพรุ่งนี้ทับ")

    # 4) reset ระหว่าง replan: แผนเก่าไม่ถูกบันทึก ไม่มีแจ้งเตือนเกิน
    seed.reset()
    db.run("UPDATE requests SET vehicle_id=NULL, seq=NULL, eta_min=NULL WHERE date=?", (today,))
    res = {}
    plans_before = db.one("SELECT COUNT(*) AS n FROM plans WHERE date=?", (today,))["n"]
    t = threading.Thread(target=lambda: res.update(plan=dispatch.replan("selftest-race", today, notify_drivers=True)))
    t.start()
    time.sleep(0.3)
    seed.reset()
    t.join(60)
    ok(res.get("plan") is None, "replan ที่ถูก reset คั่นกลางคืน None (ทิ้งผล)")
    n_plans = db.one("SELECT COUNT(*) AS n FROM plans WHERE date=?", (today,))["n"]
    ok(n_plans <= plans_before + 1, f"มีแผนวันนี้เพิ่มไม่เกินของ reset ({plans_before} -> {n_plans})")
    ok(db.one("SELECT COUNT(*) AS n FROM plans WHERE reason='selftest-race'")["n"] == 0, "ไม่มีแผนจาก replan ที่ถูกทิ้ง")
    n_job = db.one("SELECT COUNT(*) AS n FROM notifications WHERE kind='job_new'")["n"]
    ok(n_job == 0, f"ไม่มีแจ้งเตือน job_new เกิน ({n_job})")

    # 5) replan ซ้อนวันเดียวกันรอคิว + แจ้งเตือนคนขับครั้งเดียวต่องาน
    db.run("UPDATE requests SET vehicle_id=NULL, seq=NULL, eta_min=NULL, driver_ack_vehicle=NULL WHERE date=?", (today,))
    rs = []
    ts = [threading.Thread(target=lambda: rs.append(dispatch.replan("selftest-q", today, notify_drivers=True))) for _ in range(2)]
    [x.start() for x in ts]
    [x.join(60) for x in ts]
    ok(len(rs) == 2 and all(rs), "replan ซ้อนกัน 2 ครั้งสำเร็จทั้งคู่")
    jobs = db.q("SELECT user_id, title FROM notifications WHERE kind='job_new'")
    ok(len(jobs) > 0, f"มีแจ้งเตือน job_new ถึงคนขับ ({len(jobs)})")
    per_user = {}
    for j in jobs:
        per_user[j["user_id"]] = per_user.get(j["user_id"], 0) + 1
    ok(all(v <= 3 for v in per_user.values()), f"แจ้งเตือนต่อคนขับไม่เกิน 3 (เกิน 3 งานรวมเป็นอันเดียว) {per_user}")
    ok(any(j["title"].startswith("งานใหม่") for j in jobs), "หัวข้อขึ้นต้น 'งานใหม่'")

    print(f"\nสรุป: ไม่ผ่าน {fails} ข้อ")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
