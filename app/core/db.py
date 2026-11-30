"""SQLite ไฟล์เดียว (WAL) เชื่อมต่อแยกต่อเธรด · LOCK สำหรับคำสั่งเขียนสำคัญ"""
import json
import sqlite3
import threading
from contextlib import contextmanager

from app.core.config import db_path

LOCK = threading.RLock()
_local = threading.local()

# ตารางทั้งหมดตาม contract.md (คอลัมน์แต่ละตัวคั่นด้วย , และห้ามมี , ในนิยามคอลัมน์)
TABLES: dict[str, str] = {
    "users": "id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, pw_hash TEXT NOT NULL, role TEXT NOT NULL, "
             "display_name TEXT, member_type TEXT, phone TEXT, address TEXT, lat REAL, lng REAL, vehicle_id INTEGER, "
             "partner_id INTEGER, points REAL DEFAULT 0, is_demo INTEGER DEFAULT 0",
    "sessions": "token_hash TEXT PRIMARY KEY, user_id INTEGER NOT NULL, created_at TEXT",
    "kv": "key TEXT PRIMARY KEY, value TEXT",
    "materials": "code TEXT PRIMARY KEY, name_th TEXT, price_per_kg REAL, kg_per_piece REAL, accepted INTEGER DEFAULT 1, "
                 "factory INTEGER, color TEXT, sort INTEGER DEFAULT 0",
    "vehicles": "id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, plate TEXT, capacity_units INTEGER, color TEXT, "
                "active INTEGER DEFAULT 1, driver_user_id INTEGER, inactive_reason TEXT",
    "partners": "id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, name TEXT, contact TEXT, phone TEXT, email TEXT, "
                "address TEXT, lat REAL, lng REAL, materials TEXT",
    "partner_prices": "id INTEGER PRIMARY KEY AUTOINCREMENT, partner_id INTEGER, material TEXT, date TEXT, price REAL, source TEXT",
    "photos": "id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, created_at TEXT, thumb BLOB, image BLOB, ai_json TEXT, "
              "ai_mode TEXT, ai_error TEXT, request_id INTEGER",
    "requests": "id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, created_at TEXT, date TEXT, lat REAL, lng REAL, address TEXT, "
                "window_id INTEGER, window_start TEXT, window_end TEXT, status TEXT DEFAULT 'pending', code6 TEXT, units INTEGER, "
                "est_kg REAL, est_value REAL, actual_kg REAL, points REAL, flags TEXT DEFAULT '[]', vehicle_id INTEGER, eta_min INTEGER, "
                "seq INTEGER, confirmed_at TEXT, confirm_dist_m REAL, picked_at TEXT, delivered_at TEXT, driver_ack_vehicle INTEGER, "
                "allow_training INTEGER DEFAULT 0, note TEXT, is_demo INTEGER DEFAULT 0",
    "bags": "id INTEGER PRIMARY KEY AUTOINCREMENT, request_id INTEGER, letter TEXT, label TEXT, name TEXT, photo_id INTEGER, box TEXT, "
            "container_type TEXT, size TEXT, mixed INTEGER DEFAULT 0, count_mode TEXT, visibility TEXT, ai_items TEXT, items TEXT, "
            "est_kg REAL, accepted INTEGER, found INTEGER, mismatch INTEGER, actual_kg REAL",
    "plans": "id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, date TEXT, reason TEXT, plan TEXT",
    "commands": "id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, user_id INTEGER, text TEXT, parsed TEXT, mode TEXT, reply TEXT",
    "ai_calls": "id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT, provider TEXT, model TEXT, task TEXT, duration_ms INTEGER, "
                "queue_ms INTEGER, prompt_tokens INTEGER, completion_tokens INTEGER, ok INTEGER, fallback INTEGER, error TEXT, "
                "user_id INTEGER, trace_id TEXT, step TEXT, summary TEXT",
    "notifications": "id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, kind TEXT, title TEXT, body TEXT, link TEXT, "
                     "request_id INTEGER, dropoff_id INTEGER, created_at TEXT, read_at TEXT",
    "dropoffs": "id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT, vehicle_id INTEGER, partner_id INTEGER, status TEXT DEFAULT 'open', "
                "code6 TEXT, created_at TEXT, confirmed_at TEXT, confirm_dist_m REAL, received_at TEXT, load_kg REAL, is_demo INTEGER DEFAULT 0, "
                "weighed_kg REAL, amount REAL, pay_method TEXT, pay_ref TEXT, partner_ack_at TEXT, flags TEXT DEFAULT '[]', note TEXT",
    "dropoff_items": "id INTEGER PRIMARY KEY AUTOINCREMENT, dropoff_id INTEGER, material TEXT, load_kg REAL, weighed_kg REAL, "
                     "price_per_kg REAL, amount REAL",
    "dropoff_requests": "dropoff_id INTEGER, request_id INTEGER, PRIMARY KEY (dropoff_id, request_id)",
    "training_samples": "id INTEGER PRIMARY KEY AUTOINCREMENT, photo_id INTEGER, request_id INTEGER, user_id INTEGER, created_at TEXT, "
                        "ai_mode TEXT, ai_model TEXT, ai_json TEXT, label_json TEXT, edited INTEGER DEFAULT 0, verified INTEGER DEFAULT 0, "
                        "approved INTEGER DEFAULT 0, used_count INTEGER DEFAULT 0",
    "pickup_checks": "id INTEGER PRIMARY KEY AUTOINCREMENT, request_id INTEGER, user_id INTEGER, created_at TEXT, photos TEXT, "
                     "ai_mode TEXT, ai_model TEXT, ai_json TEXT, verdict TEXT, decided TEXT, agreed INTEGER",
}

INDEXES = [
    "CREATE INDEX IF NOT EXISTS ix_requests_date ON requests(date, status)",
    "CREATE INDEX IF NOT EXISTS ix_requests_user ON requests(user_id)",
    "CREATE INDEX IF NOT EXISTS ix_bags_request ON bags(request_id)",
    "CREATE INDEX IF NOT EXISTS ix_notif_user ON notifications(user_id, read_at)",
    "CREATE INDEX IF NOT EXISTS ix_plans_date ON plans(date, id)",
    "CREATE INDEX IF NOT EXISTS ix_ai_calls_trace ON ai_calls(trace_id)",
    "CREATE INDEX IF NOT EXISTS ix_partner_prices ON partner_prices(partner_id, material, date)",
]

_init_done = False


def conn() -> sqlite3.Connection:
    c = getattr(_local, "c", None)
    if c is None:
        p = db_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        c = sqlite3.connect(str(p), timeout=30, isolation_level=None, check_same_thread=False)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA synchronous=NORMAL")
        c.execute("PRAGMA busy_timeout=30000")
        _local.c = c
        init()
    return c


def init() -> None:
    """สร้างตาราง + เพิ่มคอลัมน์ที่ยังไม่มี (migrate ด้วย ALTER TABLE)"""
    global _init_done
    if _init_done or getattr(_local, "initing", False):
        return
    with LOCK:
        if _init_done:
            return
        _local.initing = True  # กัน conn() เรียก init() ซ้ำในเธรดเดียวกัน
        c = conn()
        for name, cols in TABLES.items():
            c.execute(f"CREATE TABLE IF NOT EXISTS {name} ({cols})")
            have = {r["name"] for r in c.execute(f"PRAGMA table_info({name})")}
            for d in cols.split(","):
                d = d.strip()
                col = d.split()[0]
                if col in ("PRIMARY", "UNIQUE") or d.endswith(")") or col in have:
                    continue
                # ALTER TABLE เพิ่มคอลัมน์ไม่รับ PRIMARY KEY / UNIQUE / NOT NULL ที่ไม่มีค่าตั้งต้น
                d = d.replace("PRIMARY KEY", "").replace("AUTOINCREMENT", "").replace("UNIQUE", "").replace("NOT NULL", "")
                c.execute(f"ALTER TABLE {name} ADD COLUMN {d}")
        for ix in INDEXES:
            c.execute(ix)
        _local.initing = False
        _init_done = True


def q(sql: str, args=()) -> list[dict]:
    return [dict(r) for r in conn().execute(sql, args).fetchall()]


def one(sql: str, args=()) -> dict | None:
    r = conn().execute(sql, args).fetchone()
    return dict(r) if r else None


def run(sql: str, args=()) -> int:
    with LOCK:
        return conn().execute(sql, args).lastrowid


@contextmanager
def tx():
    """BEGIN IMMEDIATE ภายใต้ LOCK: สำเร็จ = commit, error = rollback"""
    with LOCK:
        c = conn()
        c.execute("BEGIN IMMEDIATE")
        try:
            yield c
        except BaseException:
            c.execute("ROLLBACK")
            raise
        else:
            c.execute("COMMIT")


def kv_get(key: str, default=None):
    r = one("SELECT value FROM kv WHERE key=?", (key,))
    if r is None:
        return default
    try:
        return json.loads(r["value"])
    except (TypeError, ValueError):
        return default


def kv_set(key: str, value) -> None:
    run("INSERT INTO kv(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, json.dumps(value, ensure_ascii=False)))
