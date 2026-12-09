from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_URL = f"sqlite:///{BASE_DIR / 'contest.db'}"
SECRET_KEY = "local-contest-secret-change-me"
SESSION_COOKIE = "contest_session"
SESSION_MAX_AGE = 60 * 60 * 12  # 12 hours

DEFAULT_CONTEST_TITLE = "مسابقه پایتون و الگوریتم"
DEFAULT_DURATION_MINUTES = 90
DEFAULT_FREEZE_MINUTES = 15
DEFAULT_TIME_LIMIT_MS = 2000
