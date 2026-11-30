"""ข้อมูลตัวอย่าง (is_demo=1) seed คงที่ ได้ข้อมูลเดิมทุกครั้ง
ห้าม seed ผลของ AI: ไม่มี ai_json / pickup_checks / คำแนะนำ คำขอตัวอย่างกรอกถุงแบบ "กรอกเอง" """
import json
import logging
import random
from datetime import timedelta

from app.core import bg, clock, db, events
from app.core.security import hash_pw
from app.domain import constants as C
from app.domain import sample_config as S

log = logging.getLogger("khaya.seed")

_TABLES = ["bags", "requests", "photos", "plans", "commands", "ai_calls", "notifications", "dropoff_items",
           "dropoff_requests", "dropoffs", "training_samples", "pickup_checks", "partner_prices", "partners",
           "vehicles", "materials", "users"]


def _code(rng) -> str:
    return "".join(rng.choice(C.CODE_ALPHABET) for _ in range(6))


def _users(c, rng):
    pw = hash_pw(S.DEMO_PASSWORD)  # ใช้ hash เดียวกันทุกบัญชีตัวอย่าง (เร็วกว่า) รหัสผ่านตัวอย่างคือ demo1234
    rows = [("admin", "admin", "ผู้ดูแลระบบ", None, None, None)]
    rows += [(f"driver{i}", "driver", f"คนขับรถคันที่ {i}", None, i, None) for i in (1, 2)]
    rows += [(f"partner{i}", "partner", S.PARTNER_SAMPLES[i - 1][2], None, None, i) for i in range(1, 6)]
    rows += [(f"member{i:02d}", "member", f"สมาชิกตัวอย่าง {i:02d}", "household", None, None) for i in range(1, S.MEMBER_COUNT + 1)]
    rows += [(u, "member", name, "company", None, None) for u, name in S.COMPANIES]
    for uid, (uname, role, name, mtype, veh, part) in enumerate(rows, 1):
        lat = lng = addr = None
        if role == "member":
            lat = round(rng.uniform(*S.AREA["lat"]), 5)
            lng = round(rng.uniform(*S.AREA["lng"]), 5)
            addr = f"{rng.randint(1, 199)}/{rng.randint(1, 60)} ถ.{rng.choice(S.STREETS)} แขวง{rng.choice(S.DISTRICTS)} กรุงเทพฯ (ที่อยู่ตัวอย่าง)"
        elif role == "partner":
            p = S.PARTNER_SAMPLES[part - 1]
            lat, lng, addr = p[7], p[8], p[6]
        c.execute("INSERT INTO users(id,username,pw_hash,role,display_name,member_type,phone,address,lat,lng,vehicle_id,partner_id,points,is_demo)"
                  " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,0,1)",
                  (uid, uname, pw, role, name, mtype, f"08{uid:08d}"[:10], addr, lat, lng, veh, part))


def _reference(c, rng):
    for i, (code, name, price, kgp, acc, fac, color) in enumerate(S.MATERIAL_SAMPLES):
        c.execute("INSERT INTO materials(code,name_th,price_per_kg,kg_per_piece,accepted,factory,color,sort) VALUES(?,?,?,?,?,?,?,?)",
                  (code, name, price, kgp, acc, fac, color, i))
    for vid, name, plate, cap, color in S.VEHICLE_SAMPLES:
        drv = c.execute("SELECT id FROM users WHERE role='driver' AND vehicle_id=?", (vid,)).fetchone()
        c.execute("INSERT INTO vehicles(id,name,plate,capacity_units,color,active,driver_user_id) VALUES(?,?,?,?,?,1,?)",
                  (vid, name, plate, cap, color, drv["id"] if drv else None))
    for pid, kind, name, contact, phone, email, addr, lat, lng, mats in S.PARTNER_SAMPLES:
        c.execute("INSERT INTO partners(id,kind,name,contact,phone,email,address,lat,lng,materials) VALUES(?,?,?,?,?,?,?,?,?,?)",
                  (pid, kind, name, contact, phone, email, addr, lat, lng, json.dumps(mats)))
    base = {m[0]: m[2] for m in S.MATERIAL_SAMPLES}
    t = clock.today()
    rows = []
    for pid, _, _, _, _, _, _, _, _, mats in S.PARTNER_SAMPLES:
        for mat in mats:
            if mat == "REJECT":
                continue
            drift = 0.0
            for k in range(S.PRICE_HISTORY_DAYS - 1, -1, -1):
                drift = max(-0.05, min(0.05, drift + rng.uniform(-0.01, 0.01)))
                price = round(base[mat] * S.PARTNER_PRICE_FACTOR[pid] * (1 + drift), 2)
                rows.append((pid, mat, (t - timedelta(days=k)).isoformat(), price, S.PRICE_SOURCE))
    c.executemany("INSERT INTO partner_prices(partner_id,material,date,price,source) VALUES(?,?,?,?,?)", rows)


def _requests(c, rng):
    mats = {r["code"]: r for r in c.execute("SELECT * FROM materials").fetchall()}
    usable = [m for m, r in mats.items() if r["accepted"]]
    weights = {"PET": 5, "HDPE": 3, "OTHER_PL": 1, "CARDBOARD": 3, "PAPER": 3, "ALU": 2, "STEEL": 1, "GLASS": 2}
    members = [r["id"] for r in c.execute("SELECT id FROM users WHERE role='member' ORDER BY id").fetchall()]
    t = clock.today()
    plan = [(0, S.TODAY_REQUESTS)] + sorted(S.AHEAD_REQUESTS.items())
    now = clock.now()
    for ahead, n in plan:
        d = (t + timedelta(days=ahead)).isoformat()
        for _ in range(n):
            uid = rng.choice(members)
            u = c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
            w = rng.choice(C.WINDOWS)
            lat = round(rng.uniform(*S.AREA["lat"]), 5)
            lng = round(rng.uniform(*S.AREA["lng"]), 5)
            bag_specs = []
            total_units = 0
            for _b in range(rng.choice([1, 1, 2])):
                size = rng.choice(["S", "M", "M", "L"])
                mat = rng.choices(usable, [weights.get(m, 1) for m in usable])[0]
                lo, hi = {"S": (6, 20), "M": (15, 40), "L": (30, 70)}[size]
                items = [{"material": mat, "count": rng.randint(lo, hi)}]
                if rng.random() < 0.3:
                    m2 = rng.choices(usable, [weights.get(m, 1) for m in usable])[0]
                    if m2 != mat:
                        items.append({"material": m2, "count": rng.randint(3, 10)})
                bag_specs.append((size, items))
                total_units += C.BAG_UNITS[size]
            est_kg = est_value = 0.0
            bag_rows = []
            for size, items in bag_specs:
                kg = sum(i["count"] * mats[i["material"]]["kg_per_piece"] for i in items)
                val = sum(i["count"] * mats[i["material"]]["kg_per_piece"] * mats[i["material"]]["price_per_kg"] for i in items)
                est_kg += kg
                est_value += val
                bag_rows.append((size, items, round(kg, 3)))
            created = (now - timedelta(minutes=rng.randint(10, 600))).isoformat(timespec="seconds")
            rid = c.execute(
                "INSERT INTO requests(user_id,created_at,date,lat,lng,address,window_id,window_start,window_end,status,code6,units,est_kg,est_value,"
                "flags,allow_training,is_demo) VALUES(?,?,?,?,?,?,?,?,?,'pending',?,?,?,?,'[]',0,1)",
                (uid, created, d, lat, lng, u["address"], w["id"], w["start"], w["end"], _code(rng), total_units,
                 round(est_kg, 3), C.money(est_value))).lastrowid
            for k, (size, items, kg) in enumerate(bag_rows):
                letter = "ABCDEFGH"[k]
                c.execute(
                    "INSERT INTO bags(request_id,letter,label,name,box,container_type,size,mixed,count_mode,visibility,ai_items,items,est_kg) "
                    "VALUES(?,?,?,?,NULL,'bag',?,?,'exact','full',NULL,?,?)",
                    (rid, letter, f"{rid}-{letter}", f"ถุง {letter} (กรอกเอง)", size, 1 if len(items) > 1 else 0,
                     json.dumps(items), kg))


def populate() -> None:
    """ล้างข้อมูลตัวอย่างแล้วสร้างใหม่ (เก็บ sessions ไว้ id ผู้ใช้เดิมจึงยังใช้ได้)"""
    rng = random.Random(S.SEED)
    with db.tx() as c:
        for t in _TABLES:
            c.execute(f"DELETE FROM {t}")
        c.execute("DELETE FROM sqlite_sequence WHERE name IN (%s)" % ",".join("?" * len(_TABLES)), _TABLES)
        c.execute("DELETE FROM kv WHERE key IN ('criteria','ai_eval')")
        _users(c, rng)
        _reference(c, random.Random(S.SEED + 2))
        _requests(c, random.Random(S.SEED + 1))
        c.execute("INSERT INTO kv(key,value) VALUES('criteria',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                  (json.dumps(S.DEFAULT_CRITERIA),))


def reset() -> dict:
    """รีเซ็ตทั้งหมด: เพิ่ม data_version ภายใต้ LOCK เดียวกับการล้าง แล้วจัดเส้นทางวันนี้ + จำลองระหว่างวัน"""
    with db.LOCK:
        db.kv_set("data_version", int(db.kv_get("data_version", 0) or 0) + 1)
        populate()
    events.publish("data_changed", {"what": "reset"})
    return plan_today()


def plan_today() -> dict:
    from app.services import demo_today, dispatch
    plan = dispatch.replan("reset", clock.today(), notify_drivers=False)
    demo_today.finish_today(plan)
    return {"planned": plan is not None}


def ensure() -> None:
    """เปิดแอปครั้งแรก: ถ้ายังไม่มีผู้ใช้ให้ seed (จัดเส้นทางทำเบื้องหลัง ไม่ให้เปิดแอปช้า)"""
    if db.one("SELECT 1 AS x FROM users LIMIT 1"):
        return
    log.info("seed ข้อมูลตัวอย่างครั้งแรก")
    with db.LOCK:
        db.kv_set("data_version", int(db.kv_get("data_version", 0) or 0) + 1)
        populate()
    bg.spawn(plan_today)
