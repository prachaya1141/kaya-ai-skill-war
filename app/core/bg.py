import logging
import threading

log = logging.getLogger("khaya.bg")


def spawn(fn, *args) -> threading.Thread:
    """รัน fn ในเธรดเบื้องหลัง จับ exception แล้ว log ไม่ทำให้แอปล้ม"""
    def run():
        try:
            fn(*args)
        except Exception:
            log.exception("งานเบื้องหลังล้มเหลว: %s", getattr(fn, "__name__", fn))
    t = threading.Thread(target=run, daemon=True)
    t.start()
    return t
