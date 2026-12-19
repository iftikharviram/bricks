from collections.abc import Generator

from fastapi import Request
from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

engine_kwargs = {
    "echo": settings.DB_ECHO,
    "pool_pre_ping": True,
}
if settings.DATABASE_URL.startswith("postgresql"):
    engine_kwargs.update({
        "pool_size": settings.DB_POOL_SIZE,
        "max_overflow": settings.DB_MAX_OVERFLOW,
    })

engine = create_engine(settings.DATABASE_URL, **engine_kwargs)

SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    pass


def set_db_tenant(db: Session, tenant_id: int) -> None:
    db.info["tenant_id"] = tenant_id
    if settings.DATABASE_URL.startswith("postgresql"):
        # psycopg3 binds parameters server-side ($1), which SET statements do
        # not accept (syntax error). The value is cast to int so direct
        # interpolation is injection-safe.
        db.execute(text(f"SET LOCAL app.tenant_id = '{int(tenant_id)}'"))


def get_db(request: Request) -> Generator[Session, None, None]:
    db = SessionLocal()
    tenant_id = getattr(request.state, "tenant_id", None)
    user_id = getattr(request.state, "user_id", None)
    if tenant_id is not None:
        set_db_tenant(db, tenant_id)
    if user_id is not None:
        db.info["user_id"] = user_id

    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
