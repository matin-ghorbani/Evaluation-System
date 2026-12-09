from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.auth import get_current_user
from app.db import get_db
from app.models import Submission, User
from app.services import contest_status, get_contest, parse_detail, sync_contest_timer

router = APIRouter(tags=["submissions"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/submissions", response_class=HTMLResponse)
def submissions_list(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
):
    if user is None:
        return RedirectResponse("/login", status_code=303)

    query = (
        select(Submission)
        .options(joinedload(Submission.problem), joinedload(Submission.user))
        .order_by(Submission.created_at.desc())
    )
    if not user.is_admin:
        query = query.where(Submission.user_id == user.id)

    submissions = db.scalars(query).unique().all()
    return templates.TemplateResponse(
        request,
        "submissions.html",
        {
            "user": user,
            "contest": contest_status(sync_contest_timer(db, get_contest(db))),
            "submissions": submissions,
        },
    )


@router.get("/submissions/{submission_id}", response_class=HTMLResponse)
def submission_detail(
    submission_id: int,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
):
    if user is None:
        return RedirectResponse("/login", status_code=303)

    submission = db.scalar(
        select(Submission)
        .options(joinedload(Submission.problem), joinedload(Submission.user))
        .where(Submission.id == submission_id)
    )
    if submission is None:
        return HTMLResponse("ارسال پیدا نشد", status_code=404)
    if not user.is_admin and submission.user_id != user.id:
        return HTMLResponse("دسترسی مجاز نیست", status_code=403)

    return templates.TemplateResponse(
        request,
        "submission_detail.html",
        {
            "user": user,
            "contest": contest_status(sync_contest_timer(db, get_contest(db))),
            "submission": submission,
            "details": parse_detail(submission.detail_json),
        },
    )
