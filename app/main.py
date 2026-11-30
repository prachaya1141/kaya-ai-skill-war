import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routers import (admin, admin_demo, admin_impact, admin_ops, ai_admin, analyze, dropoff, driver,
                             driver_ai, general, member, prices)
from app.core import db, events
from app.core.errors import AppError
from app.services import seed

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    events.bind_loop(asyncio.get_running_loop())
    db.init()
    await asyncio.to_thread(seed.ensure)
    yield


app = FastAPI(title="Khaya", lifespan=lifespan)


@app.exception_handler(AppError)
async def app_error(_: Request, e: AppError):
    return JSONResponse({"detail": e.message}, status_code=e.status)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, e: RequestValidationError):
    fields = ", ".join(".".join(str(p) for p in err["loc"] if p != "body") for err in e.errors())
    return JSONResponse({"detail": f"ข้อมูลที่ส่งมาไม่ถูกต้อง ตรวจช่อง: {fields}"}, status_code=422)


for m in (general, admin, analyze, member, driver, driver_ai, ai_admin, dropoff, admin_ops, prices, admin_demo, admin_impact):
    app.include_router(m.router)

DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"

if (DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")


@app.get("/{path:path}", include_in_schema=False)
def spa(path: str):
    if path.startswith("api/"):
        raise HTTPException(status_code=404, detail="ไม่พบเส้นทางนี้")
    file = (DIST / path).resolve()
    if path and file.is_file() and DIST in file.parents:
        return FileResponse(file)
    index = DIST / "index.html"
    if index.is_file():
        return FileResponse(index)
    raise HTTPException(status_code=404, detail="ยังไม่ได้ build หน้าเว็บ")
