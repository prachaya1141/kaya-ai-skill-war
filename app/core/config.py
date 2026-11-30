"""อ่าน .env สดตาม mtime (แก้ไฟล์แล้วมีผลทันที) ค่าจาก environment ของโปรเซสใช้เป็นค่าสำรอง"""
import os
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
ENV_FILE = ROOT / ".env"
_lock = threading.Lock()
_cache: dict = {"mtime": None, "vals": {}}


def _load() -> dict:
    try:
        mtime = ENV_FILE.stat().st_mtime
    except OSError:
        return {}
    with _lock:
        if _cache["mtime"] != mtime:
            vals = {}
            for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                vals[k.strip()] = v.strip().strip('"').strip("'")
            _cache["vals"], _cache["mtime"] = vals, mtime
        return _cache["vals"]


def env(key: str, default: str = "") -> str:
    vals = _load()
    if key in vals:
        return vals[key]
    return os.environ.get(key, default)


def ai_provider() -> str:
    """'ollama' | 'claude' | 'mock' | '' (ว่าง = ให้ app/ai เลือกเอง ไม่ตกไป mock)"""
    v = env("AI_PROVIDER", "").strip().lower()
    return v if v in ("ollama", "claude", "mock") else ""


def db_path() -> Path:
    return Path(env("DB_PATH", str(ROOT / "data" / "khaya.db")))
