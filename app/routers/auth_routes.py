from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import (
    create_session_token,
    get_current_user,
    verify_password,
)
from app.config import SESSION_COOKIE, SESSION_MAX_AGE
from app.db import get_db
from app.models import User
from app.services import contest_status, get_contest, sync_contest_timer

router = APIRouter(tags=["auth"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/login", response_class=HTMLResponse)
def login_page(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
):
    if user:
        return RedirectResponse("/problems", status_code=303)
    return templates.TemplateResponse(
        request,
        "login.html",
        {
            "user": None,
            "error": None,
            "contest": contest_status(sync_contest_timer(db, get_contest(db))),
        },
    )


@router.post("/login", response_class=HTMLResponse)
def login_submit(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    username: Annotated[str, Form()],
    password: Annotated[str, Form()],
):
    found = db.scalar(select(User).where(User.username == username.strip()))
    if found is None or not verify_password(password, found.password_hash):
        return templates.TemplateResponse(
            request,
            "login.html",
            {
                "user": None,
                "error": "نام کاربری یا رمز عبور اشتباه است.",
                "contest": contest_status(sync_contest_timer(db, get_contest(db))),
            },
            status_code=400,
        )

    response = RedirectResponse(
        "/admin" if found.is_admin else "/problems",
        status_code=303,
    )
    response.set_cookie(
        key=SESSION_COOKIE,
        value=create_session_token(found.id),
        max_age=SESSION_MAX_AGE,
        httponly=True,
        samesite="lax",
    )
    return response


@router.post("/logout")
def logout():
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie(SESSION_COOKIE)
    return response
