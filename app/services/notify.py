"""แจ้งเตือนในระบบ: บันทึกลงตาราง notifications แล้วส่ง SSE `notify` ถึงผู้รับโดยตรง"""
from app.core import clock, db, events


def push(user_ids, kind: str, title: str, body: str, link: str | None = None,
         request_id: int | None = None, dropoff_id: int | None = None) -> list[int]:
    ids = []
    for uid in dict.fromkeys(user_ids or []):
        nid = db.run(
            "INSERT INTO notifications(user_id,kind,title,body,link,request_id,dropoff_id,created_at) VALUES(?,?,?,?,?,?,?,?)",
            (uid, kind, title, body, link, request_id, dropoff_id, clock.now().isoformat(timespec="seconds")),
        )
        ids.append(nid)
        events.publish("notify", {"id": nid, "kind": kind, "title": title, "body": body, "link": link}, [uid])
    return ids


def admins() -> list[int]:
    return [r["id"] for r in db.q("SELECT id FROM users WHERE role='admin' ORDER BY id")]


def drivers_of(vehicle_id) -> list[int]:
    return [r["id"] for r in db.q("SELECT id FROM users WHERE role='driver' AND vehicle_id=? ORDER BY id", (vehicle_id,))]


def partner_users(partner_id) -> list[int]:
    return [r["id"] for r in db.q("SELECT id FROM users WHERE role='partner' AND partner_id=? ORDER BY id", (partner_id,))]
