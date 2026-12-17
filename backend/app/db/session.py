"""Database engine, small-footprint connection pooling, and transaction-local RLS helpers."""

from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Create SQLAlchemy engine using the restricted runtime database role."""
    settings = get_settings()
    return create_engine(
        settings.database_url,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_pre_ping=True,
        pool_recycle=1800,
    )


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    """Return configured SQLAlchemy sessionmaker."""
    return sessionmaker(
        bind=get_engine(),
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )


def set_rls_context(
    db: Session,
    *,
    user_id: str | None = None,
    roles: tuple[str, ...] | list[str] = (),
    clinic_id: str | None = None,
) -> None:
    """Set transaction-local PostgreSQL GUCs for Row-Level Security.

    Uses `SET LOCAL` (is_local=true) so settings are strictly scoped to the active
    transaction and automatically cleared upon COMMIT/ROLLBACK, preventing identity
    leakage across pooled database connections.
    """
    roles_csv = ",".join(sorted({r.strip().upper() for r in roles if r.strip()}))
    db.execute(
        text(
            """
            SELECT
                set_config('app.current_user_id', :user_id, true),
                set_config('app.current_user_roles', :roles, true),
                set_config('app.current_clinic_id', :clinic_id, true)
            """
        ),
        {
            "user_id": user_id or "",
            "roles": roles_csv,
            "clinic_id": clinic_id or "",
        },
    )


def get_db() -> Generator[Session]:
    """Yield a transactional database session with clean RLS context defaults."""
    session_factory = get_session_factory()
    db = session_factory()
    try:
        # Ensure clean empty transaction-local context at start of every request
        set_rls_context(db)
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
