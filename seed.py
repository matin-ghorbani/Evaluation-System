"""Initialize database with contest, users, and 7 sample problems."""

from __future__ import annotations

from app.auth import hash_password
from app.db import Base, SessionLocal, engine
from app.models import Contest, Problem, SampleIO, TestCase, User
from app.services import full_duration_seconds



PROBLEMS = [
    {
        "slug": "sum-two",
        "title": "جمع دو عدد",
        "score": 50,
        "order": 1,
        "difficulty": "very_easy",
        "time_estimate": 1,
        "test_score": 10,
        "statement_md": """# جمع دو عدد

دو عدد صحیح از ورودی دریافت کنید و مجموع آن‌ها را چاپ کنید.

## ورودی
در یک خط، دو عدد صحیح `a` و `b` با یک فاصله از هم داده می‌شوند.

$$-10^6 \\le a,b \\le 10^6$$

## خروجی
مجموع دو عدد را چاپ کنید.
""",
        "samples": [
            ("12 8", "20"),
            ("-5 12", "7"),
        ],
        "tests": [
            ("3 5", "8"),
            ("-2 7", "5"),
            ("0 0", "0"),
            ("1000000 -1000000", "0"),
            ("-15 -25", "-40"),
        ],
    },

    {
        "slug": "count-even",
        "title": "شمارش اعداد زوج",
        "score": 75,
        "order": 2,
        "difficulty": "easy",
        "time_estimate": 2,
        "test_score": 15,
        "statement_md": """# شمارش اعداد زوج

یک لیست از اعداد صحیح به شما داده می‌شود.
تعداد اعداد زوج موجود در لیست را محاسبه و چاپ کنید.

## ورودی
- خط اول شامل عدد صحیح `n`، تعداد اعداد لیست است.
- خط دوم شامل `n` عدد صحیح است.

$$1 \\le n \\le 1000$$
$$-10^4 \\le a_i \\le 10^4$$

## خروجی
تعداد اعداد زوج را چاپ کنید.
""",
        "samples": [
            ("6\n2 7 8 11 14 15", "3"),
            ("4\n1 3 5 7", "0"),
        ],
        "tests": [
            ("5\n1 2 3 4 5", "2"),
            ("4\n2 4 6 8", "4"),
            ("1\n7", "0"),
            ("3\n0 0 1", "2"),
            ("7\n10 20 30 1 3 5 8", "4"),
        ],
    },

    {
        "slug": "digit-sum",
        "title": "مجموع ارقام",
        "score": 100,
        "order": 3,
        "difficulty": "easy",
        "time_estimate": 3,
        "test_score": 20,
        "statement_md": """# مجموع ارقام

یک عدد صحیح نامنفی به شما داده می‌شود.
مجموع رقم‌های آن را محاسبه و چاپ کنید.

برای مثال:

$$5 + 8 + 3 + 2 = 18$$

## ورودی
یک عدد صحیح نامنفی `n`.

$$0 \\le n \\le 10^9$$

## خروجی
مجموع رقم‌های عدد را چاپ کنید.
""",
        "samples": [
            ("5832", "18"),
            ("9005", "14"),
        ],
        "tests": [
            ("12345", "15"),
            ("9999", "36"),
            ("0", "0"),
            ("100000", "1"),
            ("987654321", "45"),
        ],
    },

    {
        "slug": "count-vowels",
        "title": "شمارش حروف صدادار",
        "score": 125,
        "order": 4,
        "difficulty": "easy_medium",
        "time_estimate": 4,
        "test_score": 25,
        "statement_md": """# شمارش حروف صدادار

یک رشته انگلیسی به شما داده می‌شود.
تعداد حروف صدادار موجود در رشته را محاسبه و چاپ کنید.

حروف صدادار عبارت‌اند از:

`a, e, i, o, u`

حروف بزرگ و کوچک تفاوتی ندارند.
برای مثال `A` و `a` هر دو یک حرف صدادار محسوب می‌شوند.

## ورودی
یک خط شامل رشته‌ای از حروف انگلیسی.

$$1 \\le |s| \\le 1000$$

رشته فقط شامل حروف انگلیسی و فاصله است.

## خروجی
تعداد حروف صدادار رشته را چاپ کنید.
""",
        "samples": [
            ("Programming", "3"),
            ("HELLO WORLD", "3"),
        ],
        "tests": [
            ("Python", "1"),
            ("AEIOU", "5"),
            ("bcdfg", "0"),
            ("Education", "5"),
            ("aAbBcCdDeE", "4"),
        ],
    },

    {
        "slug": "longest-word",
        "title": "طولانی‌ترین کلمه",
        "score": 150,
        "order": 5,
        "difficulty": "medium",
        "time_estimate": 5,
        "test_score": 30,
        "statement_md": """# طولانی‌ترین کلمه

یک جمله شامل چند کلمه به شما داده می‌شود.
طولانی‌ترین کلمه جمله را پیدا کرده و چاپ کنید.

اگر چند کلمه طول یکسانی داشته باشند،
باید اولین کلمه‌ای را چاپ کنید که به این طول رسیده است.

## ورودی
یک خط شامل چند کلمه انگلیسی که با فاصله از یکدیگر جدا شده‌اند.

## خروجی
طولانی‌ترین کلمه را چاپ کنید.

## محدودیت‌ها
- حداقل یک کلمه در ورودی وجود دارد.
- طول هر کلمه حداکثر ۱۰۰ کاراکتر است.
- کلمات فقط با فاصله از یکدیگر جدا شده‌اند.
""",
        "samples": [
            ("Python is very interesting", "interesting"),
            ("apple banana orange", "banana"),
        ],
        "tests": [
            ("cat dog elephant lion", "elephant"),
            ("one two three ten", "three"),
            ("Python programming language", "programming"),
            ("a bb ccc dddd", "dddd"),
            ("hello world python coding", "python"),
        ],
    },

    {
        "slug": "analyze-scores",
        "title": "تحلیل نمرات",
        "score": 200,
        "order": 6,
        "difficulty": "medium",
        "time_estimate": 6,
        "test_score": 40,
        "statement_md": """# تحلیل نمرات

نمرات تعدادی دانش‌آموز به شما داده می‌شود.

ابتدا میانگین نمرات را محاسبه کنید.
سپس تعداد دانش‌آموزانی را پیدا کنید که نمره آن‌ها بزرگ‌تر یا مساوی میانگین است.

برای حل این مسئله، تابعی به نام `calculate_average` برای محاسبه میانگین نمرات بنویسید.

## ورودی
- خط اول شامل عدد `n`، تعداد دانش‌آموزان است.
- خط دوم شامل `n` نمره صحیح است.

$$1 \\le n \\le 1000$$
$$0 \\le score_i \\le 20$$

## خروجی
- خط اول: میانگین نمرات با یک رقم اعشار.
- خط دوم: تعداد دانش‌آموزانی که نمره آن‌ها بزرگ‌تر یا مساوی میانگین است.
""",
        "samples": [
            ("5\n10 15 20 12 18", "15.0\n3"),
            ("4\n10 10 10 10", "10.0\n4"),
        ],
        "tests": [
            ("3\n10 20 15", "15.0\n2"),
            ("5\n0 0 0 0 0", "0.0\n5"),
            ("4\n5 10 15 20", "12.5\n2"),
            ("1\n17", "17.0\n1"),
            ("6\n12 12 12 12 12 18", "13.0\n1"),
        ],
    },

    {
        "slug": "best-robot",
        "title": "بهترین ربات",
        "score": 300,
        "order": 7,
        "difficulty": "medium",
        "time_estimate": 8,
        "test_score": 50,
        "statement_md": """# بهترین ربات

در یک مسابقه رباتیک، سرعت چند ربات اندازه‌گیری شده است.
اطلاعات هر ربات شامل نام و سرعت آن است.

برنامه‌ای بنویسید که ربات دارای بیشترین سرعت را پیدا کرده
و نام و سرعت آن را چاپ کند.

اگر چند ربات سرعت یکسان و بیشینه داشته باشند،
رباتی را انتخاب کنید که زودتر در ورودی آمده است.

## ورودی
- خط اول شامل عدد `n`، تعداد ربات‌ها است.
- در هر یک از `n` خط بعدی، نام ربات و سرعت آن با یک فاصله داده می‌شود.

$$1 \\le n \\le 100$$
$$0 \\le speed_i \\le 1000$$

نام ربات‌ها فقط شامل حروف انگلیسی هستند و فاصله ندارند.

## خروجی
- خط اول: نام ربات برنده.
- خط دوم: سرعت آن ربات.
""",
        "samples": [
            (
                "4\nAlpha 12\nBeta 18\nGamma 15\nDelta 10",
                "Beta\n18",
            ),
            (
                "3\nAlpha 20\nBeta 20\nGamma 15",
                "Alpha\n20",
            ),
        ],
        "tests": [
            ("2\nA 10\nB 20", "B\n20"),
            ("3\nAlpha 15\nBeta 25\nGamma 18", "Beta\n25"),
            ("3\nA 50\nB 50\nC 50", "A\n50"),
            ("1\nRobot 100", "Robot\n100"),
            ("4\nA 0\nB 0\nC 5\nD 3", "C\n5"),
            (
                "5\nR1 12\nR2 35\nR3 35\nR4 20\nR5 10",
                "R2\n35",
            ),
        ],
    },
]



USERS = [
    ("admin", "admin123", "مدیر سیستم", True),
    ("student1", "pass123", "دانش‌آموز ۱", False),
    ("student2", "pass123", "دانش‌آموز ۲", False),
    ("student3", "pass123", "دانش‌آموز ۳", False),
]


def seed() -> None:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        for username, password, display_name, is_admin in USERS:
            db.add(
                User(
                    username=username,
                    password_hash=hash_password(password),
                    display_name=display_name,
                    is_admin=is_admin,
                )
            )

        contest = Contest(
            title="مسابقه پایتون و الگوریتم",
            duration_minutes=90,
            freeze_minutes=15,
            status="idle",
            deadline_at=None,
            remaining_seconds=90 * 60,
        )
        contest.remaining_seconds = full_duration_seconds(contest)
        db.add(contest)

        for item in PROBLEMS:
            problem = Problem(
                slug=item["slug"],
                title=item["title"],
                statement_md=item["statement_md"],
                score=item["score"],
                time_limit_ms=2000,
                order=item["order"],
                is_visible=True,
            )
            db.add(problem)
            db.flush()

            for inp, out in item["samples"]:
                db.add(SampleIO(problem_id=problem.id, input_text=inp, output_text=out))
            for inp, out in item["tests"]:
                db.add(
                    TestCase(
                        problem_id=problem.id,
                        input_text=inp,
                        output_text=out,
                        is_sample=False,
                    )
                )

        db.commit()
        print("Seed completed successfully.")
        print("Admin: admin / admin123")
        print("Students: student1..3 / pass123")
        print("Contest is idle. Admin must press Start in /admin.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
