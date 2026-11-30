"""ตรวจชั้น AI โดยไม่พึ่ง app/core จริง (ตัวแทนชั่วคราวอยู่ในไฟล์นี้)"""
import glob
import json
import os
import sqlite3
import sys
import types

sys.path.insert(0, os.getcwd())
FAILS = 0


def ok(c, m):
    global FAILS
    print(("ผ่าน  " if c else "ไม่ผ่าน  ") + m)
    FAILS += 0 if c else 1


# ---- ตัวแทน app.core ----
_kv = {}
_conn = sqlite3.connect(":memory:", check_same_thread=False)
_conn.row_factory = sqlite3.Row
_conn.execute("create table ai_calls(id integer primary key, created_at,provider,model,task,duration_ms,queue_ms,"
              "prompt_tokens,completion_tokens,ok,fallback,error,user_id,trace_id,step,summary)")
_conn.execute("create table photos(id integer primary key, image, thumb)")
_conn.execute("create table materials(code, kg_per_piece)")
_conn.executemany("insert into materials values(?,?)", [("PET", 0.03), ("ALU", 0.015), ("GLASS", 0.3)])
core = types.ModuleType("app.core")
cfg = types.ModuleType("app.core.config")
cfg.env = lambda k, d="": os.environ.get(k, d)
dbm = types.ModuleType("app.core.db")
dbm.q = lambda s, a=(): [dict(r) for r in _conn.execute(s, a).fetchall()]
dbm.one = lambda s, a=(): (dbm.q(s, a) or [None])[0]
dbm.run = lambda s, a=(): _conn.execute(s, a).lastrowid
dbm.kv_get = lambda k, d=None: _kv.get(k, d)
dbm.kv_set = lambda k, v: _kv.__setitem__(k, v)
ev = types.ModuleType("app.core.events")
PUB = []
ev.publish = lambda e, d, user_ids=None: PUB.append((e, d))
clk = types.ModuleType("app.core.clock")
import datetime
clk.now = lambda: datetime.datetime.now()
core.config, core.db, core.events, core.clock = cfg, dbm, ev, clk
sys.modules.update({"app.core": core, "app.core.config": cfg, "app.core.db": dbm,
                    "app.core.events": ev, "app.core.clock": clk})

import httpx  # noqa: E402
from app.ai import jobs, provider, settings, vision  # noqa: E402

CALLS = []
_real_get, _real_post = httpx.get, httpx.post


def trap(*a, **k):
    CALLS.append(a[0] if a else "")
    raise AssertionError("เรียกเครือข่ายทั้งที่ไม่ควร")


# 1) schema
sc = provider.json_schema(vision.Analysis)
s = json.dumps(sc)
ok("$ref" not in s and "$defs" not in s, "schema inline $ref หมด")
ok(sc["additionalProperties"] is False and set(sc["required"]) == set(sc["properties"]), "schema required ทุกช่อง")
ci = sc["properties"]["containers"]["items"]
ok(ci["additionalProperties"] is False and "box" in ci["required"], "schema ซ้อนชั้นถูกต้อง")

# 2) ตรวจผลซ้ำ
def cont(items, **kw):
    d = dict(name="ถุง", box=dict(x=100, y=100, w=500, h=400), container_type="bag", size="S",
             count_mode="exact", visibility="full", mixed=False, items=items, prep_advice="")
    d.update(kw)
    return d

a = vision.Analysis.model_validate(dict(observation="o", summary="s", confidence=.9, retake_advice="", containers=[
    cont([dict(material="PET", count=0), dict(material="PET", count=-2), dict(material="ALU", count=5)]),
    cont([dict(material="PET", count=500)], size="S"),
    cont([dict(material="PET", count=10)], visibility="partial", box=dict(x=0.9, y=0.1, w=0.5, h=0.2)),
    cont([dict(material="GLASS", count=21)], size="L"),
]))
b = vision.validate(a, {"PET": 0.03, "ALU": 0.015, "GLASS": 0.3})
ok(b[0]["items"] == [{"material": "ALU", "count": 5}] and b[0]["count_mode"] == "exact", "ตัด count<=0")
ok(b[0]["box"] == {"x": 0.1, "y": 0.1, "w": 0.5, "h": 0.4}, "แปลงกรอบ 0–1000 เป็น 0–1")
ok(b[1]["items"][0]["count"] == 60 and b[1]["count_mode"] == "estimated", "จำกัด S ≤ 60 และเป็นประมาณ")
ok(b[2]["count_mode"] == "estimated" and b[2]["box"] is None, "เห็นบางส่วน=ประมาณ กรอบผิดรูปถูกทิ้ง")
ok(b[3]["count_mode"] == "estimated" and abs(b[3]["est_kg"] - 6.3) < 1e-9, "เกิน 20 ชิ้น=ประมาณ และน้ำหนักคำนวณด้วยโค้ด")

# 3) mock เฉพาะ AI_PROVIDER=mock
png = None
try:
    from PIL import Image
    import io
    buf = io.BytesIO(); Image.new("RGB", (64, 64), "white").save(buf, "JPEG"); png = buf.getvalue()
except Exception:
    pass
_conn.execute("insert into photos(id,image,thumb) values(1,?,?)", (png, png))
os.environ["AI_PROVIDER"] = "mock"
r = vision.analyze_photo(1, 7)
ok(r["mode"] == "mock" and r["bags"] and r["bags"][0]["letter"] == "A", "mock คืนผลตาม schema")
ok(_conn.execute("select count(*) from ai_calls where trace_id is null and task='vision'").fetchone()[0] == 1,
   "บันทึก ai_calls")

# 4) ปิดสวิตช์
os.environ["AI_PROVIDER"] = ""
os.environ.pop("ANTHROPIC_API_KEY", None)
httpx.get = httpx.post = trap
settings.put({"local": False})
st = provider.status()
ok(st["provider"] == "none" and not st["warn_local"] and "Ollama" not in st["problem"], "ปิด local: ไม่ลอง Ollama ไม่มีข้อความ Ollama")
r = vision.analyze_photo(1, 7)
ok(r["mode"] == "manual" and r["bags"][0]["items"] == [], "ไม่มี AI -> manual ไม่ตกไป mock")
ok(not CALLS, "ไม่มีการเรียกเครือข่าย")
settings.put({"enabled": False, "local": True})
st = provider.status()
r = vision.analyze_photo(1, 7)
ok(st["provider"] == "off" and r["mode"] == "manual" and r["notes"] == [], "ปิด enabled -> off เงียบ ๆ")
ok(_conn.execute("select count(*) from ai_calls where ok=0").fetchone()[0] == 0, "off ไม่บันทึกว่าล้มเหลว")
settings.put({"enabled": True, "local": True, "cloud": True})
httpx.get, httpx.post = _real_get, _real_post
os.environ["OLLAMA_URL"] = "http://127.0.0.1:1"
provider._PROBE["t"] = 0
st = provider.status()
ok(st["provider"] == "none" and st["warn_local"] and st["fix"], "เปิด local แต่ต่อไม่ได้ -> เตือนพร้อมวิธีแก้ ไม่ตกไป mock")
ok(settings.get()["fewshot"] == 2 and settings.put({"fewshot": 9})["fewshot"] == 3, "settings ค่าเริ่มและขอบเขต")

# 5) jobs
import time
jid = jobs.start("t", lambda x: (jobs.progress("classify", .5), x * 2)[1], 21, user_id=1)
for _ in range(50):
    g = jobs.get(jid)
    if g["status"] in ("done", "error"):
        break
    time.sleep(.05)
ok(g["status"] == "done" and g["result"] == 42, "jobs ทำงานเสร็จ")
ok(any(e == "ai_job" and d.get("step") == "classify" for e, d in PUB), "ส่ง SSE ai_job ระหว่างทำ")

# 6) Ollama จริง (ถ้ามี)
os.environ["OLLAMA_URL"] = os.environ.get("OLLAMA_REAL", "http://host.docker.internal:11434")
provider._PROBE["t"] = 0
st = provider.status()
imgs = sorted(glob.glob("samples/*.jp*g") + glob.glob("samples/*.png"))
if st["provider"] == "ollama" and imgs:
    _conn.execute("insert into photos(id,image) values(2,?)", (open(imgs[0], "rb").read(),))
    r = vision.analyze_photo(2, 7)
    print("Ollama:", r["mode"], len(r["bags"]), "ถุง", r["notes"])
    ok(r["mode"] in ("ai_local", "manual"), "อ่านรูปจริงจาก Ollama")
else:
    print("ข้าม: ไม่มี Ollama หรือไม่มีโฟลเดอร์ samples/ (", st["provider"], len(imgs), ")")

print("\nไม่ผ่าน %d ข้อ" % FAILS if FAILS else "\nผ่านทั้งหมด")
sys.exit(1 if FAILS else 0)
