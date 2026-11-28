import os
import secrets
from datetime import UTC, datetime
from email.utils import format_datetime
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="Bootleg Python Demo")
templates = Jinja2Templates(directory=ROOT / "templates")
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/")
def home(request: Request):
    path = Path(os.getenv("MESSAGE_FILE", ROOT / "config/message.txt"))
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"message": path.read_text(encoding="utf-8").strip()},
        headers={"Cache-Control": "no-store"},
    )


@app.get("/api/time")
def current_time():
    now = datetime.now(UTC)
    return {
        "iso8601": now.isoformat(),
        "american_date": now.strftime("%m/%d/%Y"),
        "everyone_else_date": now.strftime("%d/%m/%Y"),
        "http_date": format_datetime(now, usegmt=True),
        "unix_seconds": int(now.timestamp()),
    }


@app.get("/api/random")
def random_number():
    return {"number": 1 + secrets.randbelow(100)}
