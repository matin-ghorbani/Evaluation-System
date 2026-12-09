from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user
from app.db import get_db
from app.models import Problem, SampleIO, TestCase, User
from app.services import (
    contest_status,
    get_contest,
    pause_contest_timer,
    reset_contest_timer,
    start_contest_timer,
    sync_contest_timer,
)

router = APIRouter(prefix="/admin", tags=["admin"])
templates = Jinja2Templates(directory="app/templates")


def _admin_or_redirect(user: User | None) -> RedirectResponse | None:
    if user is None:
        return RedirectResponse("/login", status_code=303)
    if not user.is_admin:
        return RedirectResponse("/problems", status_code=303)
    return None


@router.get("", response_class=HTMLResponse)
def admin_home(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
):
    redirect = _admin_or_redirect(user)
    if redirect:
        return redirect

    contest = sync_contest_timer(db, get_contest(db))
    problems = db.scalars(select(Problem).order_by(Problem.order, Problem.id)).all()
    return templates.TemplateResponse(
        request,
        "admin/index.html",
        {
            "user": user,
            "contest": contest_status(contest),
            "problems": problems,
        },
    )


@router.post("/contest/start")
def admin_start_contest(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
):
    redirect = _admin_or_redirect(user)
    if redirect:
        return redirect
    contest = get_contest(db)
    if contest is None:
        return HTMLResponse("مسابقه تعریف نشده است", status_code=404)
    start_contest_timer(db, contest)
    return RedirectResponse("/admin", status_code=303)


@router.post("/contest/pause")
def admin_pause_contest(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
):
    redirect = _admin_or_redirect(user)
    if redirect:
        return redirect
    contest = get_contest(db)
    if contest is None:
        return HTMLResponse("مسابقه تعریف نشده است", status_code=404)
    pause_contest_timer(db, contest)
    return RedirectResponse("/admin", status_code=303)


@router.post("/contest/reset")
def admin_reset_contest(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
):
    redirect = _admin_or_redirect(user)
    if redirect:
        return redirect
    contest = get_contest(db)
    if contest is None:
        return HTMLResponse("مسابقه تعریف نشده است", status_code=404)
    reset_contest_timer(contest)
    db.commit()
    return RedirectResponse("/admin", status_code=303)


@router.get("/problems/new", response_class=HTMLResponse)
def new_problem_form(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
):
    redirect = _admin_or_redirect(user)
    if redirect:
        return redirect
    return templates.TemplateResponse(
        request,
        "admin/problem_form.html",
        {
            "user": user,
            "contest": contest_status(get_contest(db)),
            "problem": None,
            "error": None,
        },
    )


@router.post("/problems/new", response_class=HTMLResponse)
def create_problem(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
    slug: Annotated[str, Form()],
    title: Annotated[str, Form()],
    statement_md: Annotated[str, Form()],
    score: Annotated[int, Form()] = 100,
    time_limit_ms: Annotated[int, Form()] = 2000,
    order: Annotated[int, Form()] = 0,
    is_visible: Annotated[str | None, Form()] = None,
):
    redirect = _admin_or_redirect(user)
    if redirect:
        return redirect

    slug = slug.strip()
    existing = db.scalar(select(Problem).where(Problem.slug == slug))
    if existing:
        return templates.TemplateResponse(
            request,
            "admin/problem_form.html",
            {
                "user": user,
                "contest": contest_status(get_contest(db)),
                "problem": None,
                "error": "اسلاگ تکراری است.",
                "form": {
                    "slug": slug,
                    "title": title,
                    "statement_md": statement_md,
                    "score": score,
                    "time_limit_ms": time_limit_ms,
                    "order": order,
                    "is_visible": bool(is_visible),
                },
            },
            status_code=400,
        )

    problem = Problem(
        slug=slug,
        title=title.strip(),
        statement_md=statement_md,
        score=score,
        time_limit_ms=time_limit_ms,
        order=order,
        is_visible=bool(is_visible),
    )
    db.add(problem)
    db.commit()
    db.refresh(problem)
    return RedirectResponse(f"/admin/problems/{problem.id}", status_code=303)


@router.get("/problems/{problem_id}", response_class=HTMLResponse)
def edit_problem_page(
    problem_id: int,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
):
    redirect = _admin_or_redirect(user)
    if redirect:
        return redirect

    problem = db.scalar(
        select(Problem)
        .options(selectinload(Problem.samples), selectinload(Problem.test_cases))
        .where(Problem.id == problem_id)
    )
    if problem is None:
        return HTMLResponse("سوال پیدا نشد", status_code=404)

    return templates.TemplateResponse(
        request,
        "admin/problem_edit.html",
        {
            "user": user,
            "contest": contest_status(get_contest(db)),
            "problem": problem,
            "error": None,
            "message": None,
        },
    )


@router.post("/problems/{problem_id}", response_class=HTMLResponse)
def update_problem(
    problem_id: int,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
    slug: Annotated[str, Form()],
    title: Annotated[str, Form()],
    statement_md: Annotated[str, Form()],
    score: Annotated[int, Form()] = 100,
    time_limit_ms: Annotated[int, Form()] = 2000,
    order: Annotated[int, Form()] = 0,
    is_visible: Annotated[str | None, Form()] = None,
):
    redirect = _admin_or_redirect(user)
    if redirect:
        return redirect

    problem = db.scalar(
        select(Problem)
        .options(selectinload(Problem.samples), selectinload(Problem.test_cases))
        .where(Problem.id == problem_id)
    )
    if problem is None:
        return HTMLResponse("سوال پیدا نشد", status_code=404)

    slug = slug.strip()
    clash = db.scalar(select(Problem).where(Problem.slug == slug, Problem.id != problem_id))
    if clash:
        return templates.TemplateResponse(
            request,
            "admin/problem_edit.html",
            {
                "user": user,
                "contest": contest_status(get_contest(db)),
                "problem": problem,
                "error": "اسلاگ تکراری است.",
                "message": None,
            },
            status_code=400,
        )

    problem.slug = slug
    problem.title = title.strip()
    problem.statement_md = statement_md
    problem.score = score
    problem.time_limit_ms = time_limit_ms
    problem.order = order
    problem.is_visible = bool(is_visible)
    db.commit()
    return RedirectResponse(f"/admin/problems/{problem.id}?saved=1", status_code=303)


@router.post("/problems/{problem_id}/delete")
def delete_problem(
    problem_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
):
    redirect = _admin_or_redirect(user)
    if redirect:
        return redirect

    problem = db.get(Problem, problem_id)
    if problem:
        db.delete(problem)
        db.commit()
    return RedirectResponse("/admin", status_code=303)


@router.post("/problems/{problem_id}/samples")
def add_sample(
    problem_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
    input_text: Annotated[str, Form()],
    output_text: Annotated[str, Form()],
):
    redirect = _admin_or_redirect(user)
    if redirect:
        return redirect

    problem = db.get(Problem, problem_id)
    if problem is None:
        return HTMLResponse("سوال پیدا نشد", status_code=404)

    db.add(SampleIO(problem_id=problem.id, input_text=input_text, output_text=output_text))
    db.commit()
    return RedirectResponse(f"/admin/problems/{problem.id}", status_code=303)


@router.post("/samples/{sample_id}/delete")
def delete_sample(
    sample_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
):
    redirect = _admin_or_redirect(user)
    if redirect:
        return redirect

    sample = db.get(SampleIO, sample_id)
    problem_id = sample.problem_id if sample else None
    if sample:
        db.delete(sample)
        db.commit()
    return RedirectResponse(f"/admin/problems/{problem_id}" if problem_id else "/admin", status_code=303)


@router.post("/problems/{problem_id}/tests")
def add_test(
    problem_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
    input_text: Annotated[str, Form()],
    output_text: Annotated[str, Form()],
):
    redirect = _admin_or_redirect(user)
    if redirect:
        return redirect

    problem = db.get(Problem, problem_id)
    if problem is None:
        return HTMLResponse("سوال پیدا نشد", status_code=404)

    db.add(
        TestCase(
            problem_id=problem.id,
            input_text=input_text,
            output_text=output_text,
            is_sample=False,
        )
    )
    db.commit()
    return RedirectResponse(f"/admin/problems/{problem.id}", status_code=303)


@router.post("/tests/{test_id}/delete")
def delete_test(
    test_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User | None, Depends(get_current_user)],
):
    redirect = _admin_or_redirect(user)
    if redirect:
        return redirect

    test = db.get(TestCase, test_id)
    problem_id = test.problem_id if test else None
    if test:
        db.delete(test)
        db.commit()
    return RedirectResponse(f"/admin/problems/{problem_id}" if problem_id else "/admin", status_code=303)
