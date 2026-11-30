from datetime import date, datetime, timedelta, timezone

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("Asia/Bangkok")
except Exception:  # ไม่มี tzdata
    TZ = timezone(timedelta(hours=7))

_DAYS = ["จ.", "อ.", "พ.", "พฤ.", "ศ.", "ส.", "อา."]
_MONTHS = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]


def now() -> datetime:
    return datetime.now(TZ)


def today() -> date:
    return now().date()


def date_th(d: date) -> str:
    return f"{d.day} {_MONTHS[d.month - 1]}"


def date_label(d) -> str:
    if isinstance(d, str):
        d = date.fromisoformat(d)
    diff = (d - today()).days
    if diff == 0:
        return "วันนี้"
    if diff == 1:
        return "พรุ่งนี้"
    return f"{_DAYS[d.weekday()]} {date_th(d)}"
