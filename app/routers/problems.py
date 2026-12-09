import re
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from markdown import markdown
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user
from app.db import get_db
from app.judge import judge_submission
from app.models import Problem, Submission, User
from app.services import best_scores_for_user, contest_status, get_contest, sync_contest_timer

router = APIRouter(tags=["problems"])
templates = Jinja2Templates(directory="app/templates")

_RANGE_CONSTRAINT_LINE = re.compile(r"^\s*\$\$.*?\\le.*?\$\$\s*$")


def _require_login(user: User | None) -> RedirectResponse | None:
    if user is None:
        return RedirectResponse("/login", status_code=303)
    return None


def render_statement_html(statement_md: str) -> str:
    """Student-facing statement: hide LaTeX input-range constraints like $$1 \\le n \\le 100$$."""
    kept: list[str] = []
    for line in statement_md.splitlines():
        if _RANGE_CONSTRAINT_LINE.match(line):
            continue
        kept.append(line)
    cleaned = re.sub(r"\n{3,}", "\n\n", "\n".join(kept)).strip() + "\n"
    return markdown(cleaned, extensions=["fenced_code", "tables"])


@router.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    user: Annotated[User | None, Depends(get_current_user)],
):
    if user is None:
        return RedirectResponse("/login", status_code=303)
    if user.is_admin:
        return RedirectResponse("/admin", status_code=303)
    return RedirectResponse("/problems", status_code=303)


@router.get("/problems", response_class=HTMLResponse)
def problem_list(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
):
    redirect = _require_login(user)
    if redirect:
        return redirect

    contest = sync_contest_timer(db, get_contest(db))
    status = contest_status(contest)
    problems = db.scalars(
        select(Problem).where(Problem.is_visible.is_(True)).order_by(Problem.order, Problem.id)
    ).all()
    best = best_scores_for_user(db, user.id) if user else {}

    return templates.TemplateResponse(
        request,
        "problems.html",
        {
            "user": user,
            "contest": status,
            "problems": problems,
            "best_scores": best,
        },
    )


@router.get("/problems/{problem_id}", response_class=HTMLResponse)
def problem_detail(
    problem_id: int,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
):
    redirect = _require_login(user)
    if redirect:
        return redirect

    problem = db.scalar(
        select(Problem)
        .options(selectinload(Problem.samples))
        .where(Problem.id == problem_id, Problem.is_visible.is_(True))
    )
    if problem is None:
        return HTMLResponse("سوال پیدا نشد", status_code=404)

    contest = sync_contest_timer(db, get_contest(db))
    status = contest_status(contest)
    statement_html = render_statement_html(problem.statement_md)
    best = best_scores_for_user(db, user.id).get(problem.id, 0)

    return templates.TemplateResponse(
        request,
        "problem_detail.html",
        {
            "user": user,
            "contest": status,
            "problem": problem,
            "statement_html": statement_html,
            "best_score": best,
            "error": None,
            "success": None,
        },
    )


@router.post("/problems/{problem_id}/submit", response_class=HTMLResponse)
def submit_solution(
    problem_id: int,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
    code: Annotated[str, Form()] = "",
):
    redirect = _require_login(user)
    if redirect:
        return redirect

    problem = db.scalar(
        select(Problem)
        .options(selectinload(Problem.samples), selectinload(Problem.test_cases))
        .where(Problem.id == problem_id, Problem.is_visible.is_(True))
    )
    if problem is None:
        return HTMLResponse("سوال پیدا نشد", status_code=404)

    contest = sync_contest_timer(db, get_contest(db))
    status = contest_status(contest)
    statement_html = render_statement_html(problem.statement_md)
    best = best_scores_for_user(db, user.id).get(problem.id, 0)

    def render(error: str | None = None, success: str | None = None, code_value: str = ""):
        return templates.TemplateResponse(
            request,
            "problem_detail.html",
            {
                "user": user,
                "contest": status,
                "problem": problem,
                "statement_html": statement_html,
                "best_score": best,
                "error": error,
                "success": success,
                "code_value": code_value,
            },
            status_code=400 if error else 200,
        )

    if user.is_admin:
        return render(error="ادمین نمی‌تواند ارسال کند.", code_value=code)

    if status["paused"]:
        return render(error="مسابقه موقتاً متوقف شده است.", code_value=code)
    if not status["can_submit"]:
        if status["ended"]:
            return render(error="مسابقه به پایان رسیده است.", code_value=code)
        return render(error="مسابقه هنوز توسط ادمین شروع نشده است.", code_value=code)
    if not code.strip():
        return render(error="کد خالی است.", code_value=code)

    judge_status, score, detail_json = judge_submission(code, problem, list(problem.test_cases))
    submission = Submission(
        user_id=user.id,
        problem_id=problem.id,
        code=code,
        status=judge_status,
        score=score,
        detail_json=detail_json,
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)
    return RedirectResponse(f"/submissions/{submission.id}", status_code=303)
