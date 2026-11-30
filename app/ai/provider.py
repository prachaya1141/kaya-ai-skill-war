"""ผู้ให้บริการ AI: Ollama / Claude / mock (เฉพาะ AI_PROVIDER=mock) · คิวทีละ 1 · บันทึก ai_calls"""
import base64
import json
import threading
import time

import httpx

from app.ai import settings
from app.core import db
from app.core.config import env

_SEM = threading.Semaphore(1)
_PROBE = {"t": 0.0, "key": None, "val": None}
_PROBE_TTL = 15.0

_DROP = {"title", "default", "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum",
         "minLength", "maxLength", "minItems", "maxItems", "pattern", "examples", "description"}


def json_schema(model_cls) -> dict:
    """schema จาก pydantic model: inline $ref, additionalProperties false, required ทุกช่อง"""
    root = model_cls.model_json_schema()
    defs = root.get("$defs", {})

    def walk(n):
        if isinstance(n, list):
            return [walk(x) for x in n]
        if not isinstance(n, dict):
            return n
        if "$ref" in n:
            return walk(defs[n["$ref"].split("/")[-1]])
        out = {k: walk(v) for k, v in n.items() if k not in _DROP or k == "properties"}
        if out.get("type") == "object" or "properties" in out:
            props = out.get("properties", {})
            out["properties"] = props
            out["required"] = list(props.keys())
            out["additionalProperties"] = False
        return out

    root.pop("$defs", None)
    return walk(root)


def _mock_value(s: dict):
    if "enum" in s:
        return s["enum"][0]
    if "anyOf" in s:
        return _mock_value(s["anyOf"][0])
    t = s.get("type")
    if t == "object":
        return {k: _mock_value(v) for k, v in s.get("properties", {}).items()}
    if t == "array":
        return [_mock_value(s["items"])]
    if t == "integer":
        return 3
    if t == "number":
        return 0.3
    if t == "boolean":
        return False
    if t == "null":
        return None
    return "ตัวอย่างผลจำลอง"


def mock_parsed(model_cls):
    return model_cls.model_validate(_mock_value(json_schema(model_cls)))


# ---------- เลือกผู้ให้บริการ ----------
def _ollama_probe() -> dict:
    url = env("OLLAMA_URL", "http://host.docker.internal:11434").rstrip("/")
    model = env("OLLAMA_VISION_MODEL", "gemma4:12b")
    key = (url, model)
    now = time.time()
    if _PROBE["key"] == key and now - _PROBE["t"] < _PROBE_TTL:
        return _PROBE["val"]
    val = {"reachable": False, "has_model": False, "url": url, "model": model}
    try:
        r = httpx.get(url + "/api/tags", timeout=2.5)
        r.raise_for_status()
        names = [m.get("name", "") for m in r.json().get("models", [])]
        val["reachable"] = True
        val["has_model"] = any(n == model or n.split(":")[0] == model for n in names)
    except Exception:
        pass
    _PROBE.update(t=now, key=key, val=val)
    return val


def status() -> dict:
    """สถานะที่ใช้จริง: provider ollama|claude|mock|off|none (none = ไม่มี AI ใช้ได้ ตกไปกรอกเอง)"""
    st = settings.get()
    forced = (env("AI_PROVIDER", "") or "").strip().lower()
    out = {"provider": "none", "model": "", "ok": False, "problem": "", "fix": "",
           "reachable": None, "has_model": None, "settings": st, "warn_local": False}
    if forced == "mock":
        out.update(provider="mock", model="mock", ok=True)
        return out
    if not st["enabled"] or not (st["local"] or st["cloud"]):
        out.update(provider="off")
        return out
    has_key = bool(env("ANTHROPIC_API_KEY", ""))
    want_local = st["local"] and forced in ("", "ollama")
    want_cloud = st["cloud"] and forced in ("", "claude")
    probs = []
    if want_local:
        p = _ollama_probe()
        out["reachable"], out["has_model"] = p["reachable"], p["has_model"]
        if p["reachable"] and p["has_model"]:
            out.update(provider="ollama", model=p["model"], ok=True)
            return out
        out["warn_local"] = True
        if not p["reachable"]:
            probs.append(("เชื่อมต่อ Ollama ไม่ได้ (" + p["url"] + ")",
                          "เปิดโปรแกรม Ollama บนเครื่อง หรือกด “ปิด AI ในเครื่อง” ในหน้าตั้งค่า AI"))
        else:
            probs.append(("Ollama ยังไม่มีโมเดล " + p["model"],
                          "รัน ollama pull " + p["model"] + " หรือกด “ปิด AI ในเครื่อง”"))
    if want_cloud and has_key:
        out.update(provider="claude", model=env("ANTHROPIC_MODEL", "claude-sonnet-5-5"), ok=True)
        return out
    if want_cloud and not has_key and forced == "claude":
        probs.append(("ยังไม่ได้ตั้ง ANTHROPIC_API_KEY", "ใส่คีย์ในไฟล์ .env แล้วบันทึก (ระบบอ่านใหม่เอง)"))
    if probs:
        out["problem"], out["fix"] = probs[0]
    elif not has_key and st["cloud"] and not st["local"]:
        out["problem"] = "ยังไม่ได้ตั้ง ANTHROPIC_API_KEY"
        out["fix"] = "ใส่คีย์ในไฟล์ .env หรือเปิด “AI ในเครื่อง” — ระหว่างนี้กรอกจำนวนเองได้"
    return out


# ---------- เรียกจริง ----------
def _ollama_probe() -> dict:
    url = env("OLLAMA_URL", "http://host.docker.internal:11434").rstrip("/")
    model = env("OLLAMA_VISION_MODEL", "gemma4:12b")
    key = (url, model)
    now = time.time()
    if _PROBE["key"] == key and now - _PROBE["t"] < _PROBE_TTL:
        return _PROBE["val"]
    val = {"reachable": False, "has_model": False, "url": url, "model": model}
    try:
        r = httpx.get(url + "/api/tags", timeout=2.5)
        r.raise_for_status()
        names = [m.get("name", "") for m in r.json().get("models", [])]
        val["reachable"] = True
        val["has_model"] = any(n == model or n.split(":")[0] == model for n in names)
    except Exception:
        pass
    _PROBE.update(t=now, key=key, val=val)
    return val


def status() -> dict:
    """สถานะที่ใช้จริง: provider ollama|claude|mock|off|none (none = ไม่มี AI ใช้ได้ ตกไปกรอกเอง)"""
    st = settings.get()
    forced = (env("AI_PROVIDER", "") or "").strip().lower()
    out = {"provider": "none", "model": "", "ok": False, "problem": "", "fix": "",
           "reachable": None, "has_model": None, "settings": st, "warn_local": False}
    if forced == "mock":
        out.update(provider="mock", model="mock", ok=True)
        return out
    if not st["enabled"] or not (st["local"] or st["cloud"]):
        out.update(provider="off")
        return out
    has_key = bool(env("ANTHROPIC_API_KEY", ""))
    want_local = st["local"] and forced in ("", "ollama")
    want_cloud = st["cloud"] and forced in ("", "claude")
    probs = []
    if want_local:
        p = _ollama_probe()
        out["reachable"], out["has_model"] = p["reachable"], p["has_model"]
        if p["reachable"] and p["has_model"]:
            out.update(provider="ollama", model=p["model"], ok=True)
            return out
        out["warn_local"] = True
        if not p["reachable"]:
            probs.append(("เชื่อมต่อ Ollama ไม่ได้ (" + p["url"] + ")",
                          "เปิดโปรแกรม Ollama บนเครื่อง หรือกด “ปิด AI ในเครื่อง” ในหน้าตั้งค่า AI"))
        else:
            probs.append(("Ollama ยังไม่มีโมเดล " + p["model"],
                          "รัน ollama pull " + p["model"] + " หรือกด “ปิด AI ในเครื่อง”"))
    if want_cloud and has_key:
        out.update(provider="claude", model=env("ANTHROPIC_MODEL", "claude-sonnet-5-5"), ok=True)
        return out
    if want_cloud and not has_key and forced == "claude":
        probs.append(("ยังไม่ได้ตั้ง ANTHROPIC_API_KEY", "ใส่คีย์ในไฟล์ .env แล้วบันทึก (ระบบอ่านใหม่เอง)"))
    if probs:
        out["problem"], out["fix"] = probs[0]
    elif not has_key and st["cloud"] and not st["local"]:
        out["problem"] = "ยังไม่ได้ตั้ง ANTHROPIC_API_KEY"
        out["fix"] = "ใส่คีย์ในไฟล์ .env หรือเปิด “AI ในเครื่อง” — ระหว่างนี้กรอกจำนวนเองได้"
    return out


# ---------- เรียกจริง ----------
def _user_content(user_text, image):
    return user_text, ([base64.b64encode(image).decode()] if image else [])


def _ollama(system, user_text, image, examples, schema, model):
    url = env("OLLAMA_URL", "http://host.docker.internal:11434").rstrip("/")
    msgs = [{"role": "system", "content": system}]
    for ex_img, ex_ans in examples:
        m = {"role": "user", "content": "ตัวอย่างที่คนยืนยันแล้ว"}
        if ex_img:
            m["images"] = [base64.b64encode(ex_img).decode()]
        msgs += [m, {"role": "assistant", "content": ex_ans}]
    u = {"role": "user", "content": user_text}
    if image:
        u["images"] = [base64.b64encode(image).decode()]
    msgs.append(u)
    body = {"model": model, "messages": msgs, "stream": False, "think": False, "format": schema,
            "keep_alive": "30m",
            "options": {"temperature": 0, "num_ctx": int(env("OLLAMA_NUM_CTX", "8192") or 8192)}}
    r = httpx.post(url + "/api/chat", json=body, timeout=float(env("OLLAMA_TIMEOUT_S", "180") or 180))
    r.raise_for_status()
    d = r.json()
    return d["message"]["content"], d.get("prompt_eval_count"), d.get("eval_count")


def _claude(system, user_text, image, examples, schema, model):
    import anthropic

    def blocks(text, img):
        b = []
        if img:
            b.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                  "data": base64.b64encode(img).decode()}})
        b.append({"type": "text", "text": text})
        return b

    msgs = []
    for ex_img, ex_ans in examples:
        msgs += [{"role": "user", "content": blocks("ตัวอย่างที่คนยืนยันแล้ว", ex_img)},
                 {"role": "assistant", "content": ex_ans}]
    msgs.append({"role": "user", "content": blocks(user_text, image)})
    cli = anthropic.Anthropic(api_key=env("ANTHROPIC_API_KEY", ""), timeout=120)
    resp = cli.messages.create(
        model=model, max_tokens=4096, system=system, messages=msgs,
        extra_body={"output_config": {"format": {"type": "json_schema", "schema": schema}}})
    text = "".join(getattr(b, "text", "") for b in resp.content)
    return text, resp.usage.input_tokens, resp.usage.output_tokens


def _log(provider, model, task, dur, queue, pt, ct, ok, error, user_id, trace_id, step, summary):
    try:
        from app.core import clock
        db.run("INSERT INTO ai_calls(created_at,provider,model,task,duration_ms,queue_ms,prompt_tokens,"
               "completion_tokens,ok,fallback,error,user_id,trace_id,step,summary) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (clock.now().isoformat(timespec="seconds"), provider, model, task, dur, queue, pt, ct,
                1 if ok else 0, 0, (error or "")[:300], user_id, trace_id, step, summary))
    except Exception:
        pass  # บันทึก log ล้มต้องไม่ทำให้งานล้ม


def call(task, model_cls, system, user_text, image=None, user_id=None, examples=(), system_extra="",
         trace_id=None, step=None, summary=None) -> dict:
    """คืน {ok, provider, model, parsed, error, ms}; provider off/none = ไม่เรียกและไม่บันทึกว่าล้มเหลว"""
    st = status()
    prov = st["provider"]
    if prov in ("off", "none"):
        return {"ok": False, "provider": prov, "model": "", "parsed": None, "ms": 0,
                "error": st["problem"] and (st["problem"] + " — " + st["fix"]) or ""}
    if prov == "mock":
        parsed = mock_parsed(model_cls)
        _log("mock", "mock", task, 0, 0, 0, 0, True, "", user_id, trace_id, step, summary)
        return {"ok": True, "provider": "mock", "model": "mock", "parsed": parsed, "error": "", "ms": 0}
    schema = json_schema(model_cls)
    full_system = system + ("\n" + system_extra if system_extra else "")
    t0 = time.time()
    with _SEM:
        q_ms = int((time.time() - t0) * 1000)
        t1 = time.time()
        pt = ct = None
        try:
            fn = _ollama if prov == "ollama" else _claude
            text, pt, ct = fn(full_system, user_text, image, examples, schema, st["model"])
            parsed = model_cls.model_validate_json(text)
            err, ok = "", True
        except Exception as e:
            parsed, ok, err = None, False, f"{type(e).__name__}: {str(e)[:200]}"
            if prov == "ollama":
                _PROBE["t"] = 0.0  # ตรวจสถานะใหม่ครั้งหน้า
        ms = int((time.time() - t1) * 1000)
    _log(prov, st["model"], task, ms, q_ms, pt, ct, ok, err, user_id, trace_id, step, summary)
    return {"ok": ok, "provider": prov, "model": st["model"], "parsed": parsed, "error": err, "ms": ms}
