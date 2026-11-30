"""SSE hub: publish() เรียกได้จากทุกเธรด subscribe() ใช้ใน endpoint async"""
import asyncio
import json
import threading

_lock = threading.Lock()
_subs: list = []  # (user_id, queue)
_loop: asyncio.AbstractEventLoop | None = None


def bind_loop(loop) -> None:
    global _loop
    _loop = loop


def subscribe(user_id: int) -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue(maxsize=200)
    with _lock:
        _subs.append((user_id, q))
    return q


def unsubscribe(q) -> None:
    with _lock:
        _subs[:] = [s for s in _subs if s[1] is not q]


def _put(q, msg):
    try:
        q.put_nowait(msg)
    except asyncio.QueueFull:
        pass


def publish(event: str, data: dict | None = None, user_ids=None) -> None:
    """user_ids=None ส่งทุกคนที่เชื่อมต่อ ไม่เช่นนั้นส่งเฉพาะ user_ids"""
    msg = {"event": event, "data": data or {}}
    ids = None if user_ids is None else set(user_ids)
    with _lock:
        targets = [q for uid, q in _subs if ids is None or uid in ids]
    if not targets:
        return
    loop = _loop
    for q in targets:
        if loop is not None and loop.is_running():
            loop.call_soon_threadsafe(_put, q, msg)
        else:
            _put(q, msg)


def format_sse(msg: dict) -> str:
    return f"event: {msg['event']}\ndata: {json.dumps(msg['data'], ensure_ascii=False)}\n\n"
