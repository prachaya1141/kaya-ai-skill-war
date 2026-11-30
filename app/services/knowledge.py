"""stub — เจ้าของจริงคือ B-admin รอบ W2"""
from app.core import db


def search(text: str, materials=(), k: int = 4) -> list[dict]:
    return []


def material_context(materials=()) -> dict:
    rows = db.q("SELECT m.code, m.name_th, m.price_per_kg, m.accepted, m.factory, p.name AS partner "
                "FROM materials m LEFT JOIN partners p ON p.id=m.factory")
    want = set(materials or [])
    out = {}
    for r in rows:
        if want and r["code"] not in want:
            continue
        out[r["code"]] = {"name_th": r["name_th"], "price_per_kg": r["price_per_kg"], "accepted": bool(r["accepted"]),
                          "factory": r["factory"], "partner": r["partner"], "rule": ""}
    return out
