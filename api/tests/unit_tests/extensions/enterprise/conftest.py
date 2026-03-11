"""
Test fixtures for enterprise extension tests.
"""
import pytest
from sqlalchemy import create_engine

from core.db.session_factory import configure_session_factory, session_factory


@pytest.fixture(scope="session")
def _setup_engine_and_tables():
    """
    Create test database engine and all tables.

    This runs once per test session to:
    1. Create the in-memory SQLite engine
    2. Configure the session factory
    3. Create all database tables (both Dify core and enterprise)
    """
    # Create in-memory SQLite engine
    engine = create_engine("sqlite:///:memory:")

    # Configure session factory with this engine
    configure_session_factory(engine, expire_on_commit=False)

    # Import Dify core models first (needed for foreign key references)
    from extensions.ext_database import db
    from models import account  # noqa: F401
    from models import model  # noqa: F401

    # Import enterprise models
    from extensions.enterprise.models import Base

    # Create Dify core tables first (db.metadata contains all Dify tables)
    db.metadata.create_all(engine)

    # Create enterprise extension tables
    Base.metadata.create_all(engine)

    yield

    # Cleanup
    Base.metadata.drop_all(engine)
    db.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db_session():
    """
    Provide a database session for tests.

    The session is created from the configured session_factory
    (which uses SQLite in-memory database for unit tests).

    The session is rolled back after each test to ensure test isolation.
    """
    session = session_factory.get_session_maker()()
    try:
        yield session
        session.rollback()
    finally:
        session.close()
