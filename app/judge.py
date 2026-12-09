from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from app.models import Problem, TestCase


@dataclass
class TestResult:
    index: int
    status: str
    message: str = ""


def normalize_output(text: str) -> str:
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines)


def run_single_test(
    code_path: Path,
    stdin_data: str,
    expected: str,
    time_limit_ms: int,
    index: int,
) -> TestResult:
    try:
        completed = subprocess.run(
            [sys.executable, str(code_path)],
            input=stdin_data,
            capture_output=True,
            text=True,
            timeout=max(time_limit_ms / 1000.0, 0.1),
            encoding="utf-8",
            errors="replace",
        )
    except subprocess.TimeoutExpired:
        return TestResult(index=index, status="زمان تمام شد")
    except OSError as exc:
        return TestResult(index=index, status="خطای اجرا", message=str(exc))

    if completed.returncode != 0:
        err = (completed.stderr or completed.stdout or "").strip()
        if len(err) > 300:
            err = err[:300] + "..."
        return TestResult(index=index, status="خطای اجرا", message=err)

    actual = normalize_output(completed.stdout or "")
    expected_norm = normalize_output(expected)
    if actual == expected_norm:
        return TestResult(index=index, status="پذیرفته شد")
    return TestResult(index=index, status="پاسخ اشتباه")


def judge_submission(
    code: str,
    problem: Problem,
    test_cases: list[TestCase],
) -> tuple[str, int, str]:
    """Return (status, score, detail_json)."""
    if not test_cases:
        detail = [
            {"type": "header", "text": "خطا"},
            {"type": "info", "text": "هیچ تست‌کیسی برای این سوال تعریف نشده است."},
        ]
        return "خطا", 0, json.dumps(detail, ensure_ascii=False)

    with tempfile.TemporaryDirectory(prefix="contest_judge_") as tmp:
        code_path = Path(tmp) / "solution.py"
        code_path.write_text(code, encoding="utf-8")

        results: list[TestResult] = []
        compile_ok = True

        # Syntax check first
        try:
            compile(code, str(code_path), "exec")
        except SyntaxError as exc:
            compile_ok = False
            detail = [
                {"type": "header", "text": "خطای نحوی"},
                {
                    "type": "info",
                    "text": f"خط {exc.lineno}: {exc.msg}",
                },
            ]
            return "خطای نحوی", 0, json.dumps(detail, ensure_ascii=False)

        for i, case in enumerate(test_cases, start=1):
            result = run_single_test(
                code_path=code_path,
                stdin_data=case.input_text,
                expected=case.output_text,
                time_limit_ms=problem.time_limit_ms,
                index=i,
            )
            results.append(result)

        passed = sum(1 for r in results if r.status == "پذیرفته شد")
        total = len(results)
        score = int(round((passed / total) * problem.score)) if total else 0

        detail: list[dict] = [{"type": "header", "text": "اجرا با موفقیت انجام شد"}]
        for r in results:
            item: dict = {
                "type": "test",
                "index": r.index,
                "status": r.status,
            }
            if r.message:
                item["message"] = r.message
            detail.append(item)

        if passed == total:
            status = "پذیرفته شد"
        elif passed == 0:
            # Prefer first failure reason as overall status
            status = results[0].status if results else "رد شد"
            if status == "پذیرفته شد":
                status = "رد شد"
        else:
            status = "نمره جزئی"

        # If all failed with same runtime/timeout, keep that
        if passed == 0 and results:
            statuses = {r.status for r in results}
            if len(statuses) == 1:
                status = next(iter(statuses))

        _ = compile_ok  # syntax already handled
        return status, score, json.dumps(detail, ensure_ascii=False)
