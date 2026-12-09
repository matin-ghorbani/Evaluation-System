from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Contest, Problem, Submission, User, utcnow


def get_contest(db: Session) -> Contest | None:
    return db.scalar(select(Contest).order_by(Contest.id.asc()).limit(1))


def ensure_aware(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def full_duration_seconds(contest: Contest) -> int:
    return max(1, int(contest.duration_minutes) * 60)


def reset_contest_timer(contest: Contest) -> None:
    """Reset timer to idle full duration. Does not touch title/duration settings."""
    contest.status = "idle"
    contest.deadline_at = None
    contest.remaining_seconds = full_duration_seconds(contest)


def sync_contest_timer(db: Session, contest: Contest | None, now: datetime | None = None) -> Contest | None:
    """If a running contest passed its deadline, mark it ended."""
    if contest is None:
        return None
    now = now or utcnow()
    if contest.status == "running" and contest.deadline_at is not None:
        deadline = ensure_aware(contest.deadline_at)
        if now >= deadline:
            contest.status = "ended"
            contest.deadline_at = None
            contest.remaining_seconds = 0
            db.commit()
            db.refresh(contest)
    return contest


def start_contest_timer(db: Session, contest: Contest, now: datetime | None = None) -> Contest:
    now = now or utcnow()
    if contest.status == "ended":
        reset_contest_timer(contest)

    if contest.status == "idle":
        remaining = full_duration_seconds(contest)
    elif contest.status == "paused":
        remaining = max(0, int(contest.remaining_seconds or 0))
    elif contest.status == "running":
        return contest
    else:
        remaining = full_duration_seconds(contest)

    if remaining <= 0:
        contest.status = "ended"
        contest.deadline_at = None
        contest.remaining_seconds = 0
        db.commit()
        db.refresh(contest)
        return contest

    contest.status = "running"
    contest.remaining_seconds = remaining
    contest.deadline_at = now + timedelta(seconds=remaining)
    db.commit()
    db.refresh(contest)
    return contest


def pause_contest_timer(db: Session, contest: Contest, now: datetime | None = None) -> Contest:
    now = now or utcnow()
    if contest.status != "running" or contest.deadline_at is None:
        return contest

    deadline = ensure_aware(contest.deadline_at)
    remaining = max(0, int((deadline - now).total_seconds()))
    if remaining <= 0:
        contest.status = "ended"
        contest.deadline_at = None
        contest.remaining_seconds = 0
    else:
        contest.status = "paused"
        contest.deadline_at = None
        contest.remaining_seconds = remaining
    db.commit()
    db.refresh(contest)
    return contest


def contest_status(contest: Contest | None, now: datetime | None = None) -> dict:
    now = now or utcnow()
    if contest is None:
        return {
            "exists": False,
            "title": "مسابقه",
            "status": "idle",
            "running": False,
            "paused": False,
            "started": False,
            "ended": False,
            "frozen": False,
            "can_submit": False,
            "seconds_left": 0,
            "duration_minutes": 90,
            "freeze_minutes": 15,
            "status_label": "تعریف نشده",
        }

    status = contest.status or "idle"
    seconds_left = 0

    if status == "running" and contest.deadline_at is not None:
        deadline = ensure_aware(contest.deadline_at)
        seconds_left = max(0, int((deadline - now).total_seconds()))
        if seconds_left <= 0:
            status = "ended"
            seconds_left = 0
    elif status == "paused":
        seconds_left = max(0, int(contest.remaining_seconds or 0))
    elif status == "idle":
        seconds_left = full_duration_seconds(contest)
    else:  # ended
        seconds_left = 0
        status = "ended"

    freeze_window = max(0, int(contest.freeze_minutes) * 60)
    frozen = status == "running" and 0 < seconds_left <= freeze_window

    labels = {
        "idle": "در انتظار شروع",
        "running": "در حال برگزاری",
        "paused": "متوقف‌شده",
        "ended": "پایان‌یافته",
    }

    return {
        "exists": True,
        "title": contest.title,
        "status": status,
        "running": status == "running",
        "paused": status == "paused",
        "started": status in {"running", "paused", "ended"},
        "ended": status == "ended",
        "frozen": frozen,
        "can_submit": status == "running" and seconds_left > 0,
        "seconds_left": seconds_left,
        "duration_minutes": contest.duration_minutes,
        "freeze_minutes": contest.freeze_minutes,
        "status_label": labels.get(status, status),
    }


def best_scores_for_user(db: Session, user_id: int) -> dict[int, int]:
    rows = db.execute(
        select(
            Submission.problem_id,
            func.max(Submission.score).label("best"),
        )
        .where(Submission.user_id == user_id)
        .group_by(Submission.problem_id)
    ).all()
    return {int(pid): int(best or 0) for pid, best in rows}


def build_scoreboard(db: Session) -> list[dict]:
    problems = db.scalars(
        select(Problem).where(Problem.is_visible.is_(True)).order_by(Problem.order, Problem.id)
    ).all()
    users = db.scalars(
        select(User).where(User.is_admin.is_(False)).order_by(User.id)
    ).all()

    rows = db.execute(
        select(
            Submission.user_id,
            Submission.problem_id,
            func.max(Submission.score).label("best"),
        ).group_by(Submission.user_id, Submission.problem_id)
    ).all()
    best_map: dict[tuple[int, int], int] = {
        (int(uid), int(pid)): int(best or 0) for uid, pid, best in rows
    }

    all_subs = db.scalars(select(Submission).order_by(Submission.created_at.asc())).all()
    achieve_time: dict[tuple[int, int], datetime] = {}
    for sub in all_subs:
        key = (sub.user_id, sub.problem_id)
        best = best_map.get(key, 0)
        if best <= 0:
            continue
        if sub.score == best and key not in achieve_time:
            achieve_time[key] = ensure_aware(sub.created_at)

    board: list[dict] = []
    for user in users:
        scores: dict[int, int] = {}
        total = 0
        last_improve = None
        for p in problems:
            sc = best_map.get((user.id, p.id), 0)
            scores[p.id] = sc
            total += sc
            t = achieve_time.get((user.id, p.id))
            if t and (last_improve is None or t > last_improve):
                last_improve = t
        board.append(
            {
                "user": user,
                "scores": scores,
                "total": total,
                "last_improve": last_improve or datetime.min.replace(tzinfo=timezone.utc),
            }
        )

    board.sort(key=lambda row: (-row["total"], row["last_improve"]))
    for i, row in enumerate(board, start=1):
        row["rank"] = i
    return board


def parse_detail(detail_json: str) -> list[dict]:
    try:
        data = json.loads(detail_json or "[]")
        if isinstance(data, list):
            return data
    except json.JSONDecodeError:
        pass
    return []
