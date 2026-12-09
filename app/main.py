from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.db import SessionLocal, init_db
from app.routers import admin, auth_routes, problems, scoreboard, submissions
from app.services import get_contest, reset_contest_timer

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(title="سیستم مسابقه پایتون")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app.include_router(auth_routes.router)
app.include_router(problems.router)
app.include_router(submissions.router)
app.include_router(scoreboard.router)
app.include_router(admin.router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    # هر بار بالا آمدن سرویس: تایمر ریست شود و منتظر دکمه ادمین بماند
    db = SessionLocal()
    try:
        contest = get_contest(db)
        if contest is not None:
            reset_contest_timer(contest)
            db.commit()
    finally:
        db.close()


@app.exception_handler(404)
async def not_found(request: Request, exc):  # noqa: ANN001
    return templates.TemplateResponse(
        request,
        "error.html",
        {"status_code": 404, "message": "صفحه پیدا نشد", "user": None, "contest": {"exists": False}},
        status_code=404,
    )
