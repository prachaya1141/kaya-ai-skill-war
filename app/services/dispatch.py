"""stub — เจ้าของจริงคือ B-route รอบ W2"""
import json

from app.core import clock, db


def replan(reason: str, d=None, notify_drivers: bool = True):
    """stub: ยังไม่จัดเส้นทาง คืน None"""
    return None


def latest_plan(d=None):
    d = str(d or clock.today())
    r = db.one("SELECT plan FROM plans WHERE date=? ORDER BY id DESC LIMIT 1", (d,))
    return json.loads(r["plan"]) if r else None
