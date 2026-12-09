from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import get_db
from app.models import Problem, User
from app.services import build_scoreboard, contest_status, get_contest, sync_contest_timer

router = APIRouter(tags=["scoreboard"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/scoreboard", response_class=HTMLResponse)
def scoreboard_page(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
):
    if user is None:
        return RedirectResponse("/login", status_code=303)

    contest = sync_contest_timer(db, get_contest(db))
    status = contest_status(contest)
    problems = db.scalars(
        select(Problem).where(Problem.is_visible.is_(True)).order_by(Problem.order, Problem.id)
    ).all()

    # Students cannot see scoreboard during freeze; admin can.
    frozen_for_viewer = status["frozen"] and not user.is_admin
    board = [] if frozen_for_viewer else build_scoreboard(db)

    return templates.TemplateResponse(
        request,
        "scoreboard.html",
        {
            "user": user,
            "contest": status,
            "problems": problems,
            "board": board,
            "frozen_for_viewer": frozen_for_viewer,
        },
    )
