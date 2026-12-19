import os

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.core.config import settings
from app.models.party import Party, PartyRole
from app.models.labour import Labourer, LabourType, LabourPaymentMethod
from app.seeds.chart_of_accounts import seed_chart_of_accounts

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    settings.DATABASE_URL.replace("/bricks_db", "/bricks_test_db"),
)


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    # PostgreSQL gets an isolated database; SQLite uses an isolated file.
    if TEST_DATABASE_URL.startswith("sqlite"):
        test_engine = create_engine(TEST_DATABASE_URL)
        Base.metadata.create_all(bind=test_engine)
        test_engine.dispose()
        yield
        return

    admin_engine = create_engine(
        settings.DATABASE_URL.replace("/bricks_db", "/postgres"),
        isolation_level="AUTOCOMMIT",
    )
    with admin_engine.connect() as conn:
        conn.execute(text("DROP DATABASE IF EXISTS bricks_test_db"))
        conn.execute(text("CREATE DATABASE bricks_test_db"))
    admin_engine.dispose()

    test_engine = create_engine(TEST_DATABASE_URL)
    Base.metadata.create_all(bind=test_engine)
    test_engine.dispose()

    yield

    admin_engine = create_engine(
        settings.DATABASE_URL.replace("/bricks_db", "/postgres"),
        isolation_level="AUTOCOMMIT",
    )
    with admin_engine.connect() as conn:
        conn.execute(text("DROP DATABASE IF EXISTS bricks_test_db"))
    admin_engine.dispose()


@pytest.fixture(scope="function")
def db_session():
    engine = create_engine(TEST_DATABASE_URL)
    TestSessionLocal = sessionmaker(bind=engine)
    session = TestSessionLocal()

    seed_chart_of_accounts(session)
    session.flush()

    yield session

    session.close()
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())
    engine.dispose()


@pytest.fixture
def party(db_session):
    p = Party(name="Ali", phone="0300-1234567")
    db_session.add(p)
    db_session.flush()

    role = PartyRole(party_id=p.id, role="labour")
    db_session.add(role)
    db_session.flush()

    return p


@pytest.fixture
def labourer(db_session, party):
    l = Labourer(
        party_id=party.id,
        labour_type=LabourType.THAPAIRE,
        payment_method=LabourPaymentMethod.PER_EINT,
        is_active=True,
    )
    db_session.add(l)
    db_session.flush()

    return l
