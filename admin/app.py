from pathlib import Path

from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

import sys

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent
# импорт корневого db.py независимо от CWD
sys.path.append(str(REPO_ROOT))

from db import get_messages, update_label

app = FastAPI()
# шаблоны резолвятся от каталога admin/, независимо от CWD
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@app.get("/", response_class=HTMLResponse)
def index(request: Request, label: str | None = None):
    messages = get_messages(limit=200, label=label)
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "messages": messages}
    )


@app.post("/label")
def set_label(message_id: int = Form(...), label: str = Form(...)):
    update_label(message_id, label)
    return RedirectResponse("/", status_code=303)
