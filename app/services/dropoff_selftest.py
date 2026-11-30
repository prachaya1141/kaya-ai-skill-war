"""ทดสอบตัวเอง: docker compose exec app python -m app.services.dropoff_selftest
เตรียมข้อมูลเองในฐานข้อมูล (ล้างข้อมูลตัวอย่างแล้วสร้างใหม่) ตั้งคำขอเป็น picked พร้อม actual_kg
แล้ว sync → confirm → receive ตรวจยอดเงิน ธง delivered และ finance"""
import json
import sys

from app.core import clock, db
from app.core.errors import AppError
from app.services import dropoff, loads, seed

fails = 0


def ok(cond, msg):
    global fails
    print(("ผ่าน  " if cond else "ไม่ผ่าน ") + msg)
    if not cond:
        fails += 1


def raises(fn, status, msg):
    try:
        fn()
    except AppError as e:
        ok(e.status == status, f"{msg} ({e.status})")
        return
    ok(False, f"{msg} (ไม่เกิดข้อผิดพลาด)")


def main():
    seed.populate()
    d = str(clock.today())
    user = db.one("SELECT * FROM users WHERE role='driver' ORDER BY id LIMIT 1")
    vid = user["vehicle_id"]
    reqs = db.q("SELECT id FROM requests WHERE date=? ORDER BY id LIMIT 3", (d,))
    for r in reqs:
        db.run("UPDATE requests SET status='picked', vehicle_id=?, picked_at=? WHERE id=?", (vid, clock.now().isoformat(), r["id"]))
        for b in db.q("SELECT id, est_kg FROM bags WHERE request_id=?", (r["id"],)):
            db.run("UPDATE bags SET found=1, actual_kg=? WHERE id=?", (round((b["est_kg"] or 1) * 1.1, 3), b["id"]))
    dropoff.sync(vid, d)
    dropoff.sync(vid, d)  # เรียกซ้ำต้องไม่สร้างใบซ้ำ
    lst = dropoff.driver_list(user, d)["dropoffs"]
    ok(len(lst) >= 1, f"sync สร้างใบส่งของ ({len(lst)} ใบ)")
    ok(len({x["partner_id"] for x in lst}) == len(lst), "ไม่มีใบซ้ำปลายทางเดียวกัน")
    bags = []
    for r in reqs:
        bags += db.q("SELECT items, actual_kg, found FROM bags WHERE request_id=?", (r["id"],))
    mats = {m["code"]: m for m in db.q("SELECT * FROM materials")}
    expect = sum(sum(v.values()) for v in loads.loads_by_destination(bags, mats).values())
    ok(abs(sum(x["load_kg"] for x in lst) - expect) < 0.01, f"น้ำหนักบนรถรวม {expect:.3f} กก. ตรงสูตร")

    A = lst[0]
    weighed = [{"material": i["material"], "weighed_kg": i["load_kg"]} for i in A["items"]]
    raises(lambda: dropoff.receive(user, A["id"], weighed, "cash"), 409, "ส่งมอบก่อนยืนยันจุดถูกปฏิเสธ")
    raises(lambda: dropoff.confirm(user, A["id"], "YKD1:99999:AAAAAA", 13.8, 100.5, True), 400, "QR ของใบอื่นถูกปฏิเสธ")
    p = db.one("SELECT lat,lng FROM partners WHERE id=?", (A["partner_id"],))
    r = dropoff.confirm(user, A["id"], f"YKD1:{A['id']}:{A['code6']}", p["lat"], p["lng"], True)
    ok(r["status"] == "arrived", "ยืนยันจุดด้วย QR แล้วเป็น arrived")

    weighed[0]["weighed_kg"] = round(weighed[0]["weighed_kg"] * 1.2, 3)
    r = dropoff.receive(user, A["id"], weighed, "credit")
    prices = dropoff._latest_prices(A["partner_id"])
    exp = loads.money(sum(loads.money(w["weighed_kg"] * prices[w["material"]]) for w in weighed))
    ok(r["status"] == "received" and abs(r["amount"] - exp) < 0.005, f"ยอดเงิน {r['amount']} = {exp}")
    ok("weight_diff" in r["flags"] and "credit" in r["flags"], f"ธง {r['flags']}")

    for o in lst[1:]:
        dropoff.confirm(user, o["id"], o["code6"], None, None, True)
        dropoff.receive(user, o["id"], [{"material": i["material"], "weighed_kg": i["load_kg"]} for i in o["items"]], "cash")
    st = {x["status"] for x in db.q("SELECT status FROM requests WHERE id IN (%s)" % ",".join(str(r["id"]) for r in reqs))}
    ok(st == {"delivered"}, f"คำขอเป็น delivered หลังส่งครบ {st}")

    f = dropoff.finance(d)
    recv = round(sum(x["amount"] for x in f["dropoffs"] if x["status"] == "received"), 2)
    ok(abs(f["received"] - recv) < 0.01 and f["received_count"] == len(lst), f"finance รับแล้ว {f['received']}")
    ok(abs(f["margin"] - (f["received"] - f["member_value"])) < 0.01, f"ส่วนต่าง {f['margin']}")
    ok(f["on_vehicle_kg"] == 0, "ไม่มีของค้างบนรถ")
    pu = db.one("SELECT * FROM users WHERE role='partner' AND partner_id=?", (A["partner_id"],))
    ok(dropoff.partner_ack(pu, A["id"])["partner_ack_at"] is not None, "คู่ค้ายืนยันยอด")
    other = db.one("SELECT * FROM users WHERE role='partner' AND partner_id!=? LIMIT 1", (A["partner_id"],))
    raises(lambda: dropoff.partner_ack(other, A["id"]), 403, "คู่ค้ารายอื่นยืนยันไม่ได้")
    print(f"\nสรุป: ไม่ผ่าน {fails} ข้อ")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
