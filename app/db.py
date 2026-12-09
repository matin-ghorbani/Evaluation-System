from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import DATABASE_URL

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _existing_columns(table: str) -> set[str]:
    insp = inspect(engine)
    if table not in insp.get_table_names():
        return set()
    return {col["name"] for col in insp.get_columns(table)}


def migrate_schema() -> None:
    """Add new contest timer columns for existing SQLite databases."""
    cols = _existing_columns("contests")
    if not cols:
        return

    statements: list[str] = []
    if "status" not in cols:
        statements.append(
            "ALTER TABLE contests ADD COLUMN status VARCHAR(20) DEFAULT 'idle'"
        )
    if "deadline_at" not in cols:
        statements.append("ALTER TABLE contests ADD COLUMN deadline_at DATETIME")
    if "remaining_seconds" not in cols:
        statements.append(
            "ALTER TABLE contests ADD COLUMN remaining_seconds INTEGER DEFAULT 5400"
        )

    if not statements:
        return

    with engine.begin() as conn:
        for stmt in statements:
            conn.execute(text(stmt))
        # Normalize any existing rows after migration
        conn.execute(
            text(
                """
                UPDATE contests
                SET status = 'idle',
                    deadline_at = NULL,
                    remaining_seconds = duration_minutes * 60
                """
            )
        )


def init_db() -> None:
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    migrate_schema()
