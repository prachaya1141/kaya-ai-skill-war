"""สวิตช์ AI (kv ai_settings) · ค่าเริ่มต้นเป็นค่าตัวอย่างของระบบ"""
from app.core import db

DEFAULTS = {"enabled": True, "local": True, "cloud": True, "collect": True,
            "auto_approve": True, "hints": True, "fewshot": 2}
_BOOL = ("enabled", "local", "cloud", "collect", "auto_approve", "hints")


def get() -> dict:
    saved = db.kv_get("ai_settings", None) or {}
    out = dict(DEFAULTS)
    for k in DEFAULTS:
        if k in saved:
            out[k] = saved[k]
    return _clean(out)


def _clean(s: dict) -> dict:
    for k in _BOOL:
        s[k] = bool(s[k])
    try:
        s["fewshot"] = max(0, min(3, int(s["fewshot"])))
    except (TypeError, ValueError):
        s["fewshot"] = DEFAULTS["fewshot"]
    return s


def put(patch: dict) -> dict:
    s = get()
    s.update({k: v for k, v in (patch or {}).items() if k in DEFAULTS})
    s = _clean(s)
    db.kv_set("ai_settings", s)
    return s
