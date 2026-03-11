"""
Enterprise extension test configuration.
"""
import pytest
from sqlalchemy import Table, Column, String, inspect
from sqlalchemy.orm import Session

from core.db.session_factory import session_factory


@pytest.fixture
def db_session() -> Session:
    """
    Provide a database session for testing.

    This fixture creates a new session for each test, sets up the
    necessary tables, and ensures proper cleanup after the test completes.
    """
    from extensions.enterprise.models.base import Base

    # Get the engine from session maker
    session_maker = session_factory.get_session_maker()
    engine = session_maker.kw.get('bind')

    # Check if tenants table already exists in metadata
    if "tenants" not in Base.metadata.tables:
        # Create a mock tenants table for foreign key constraints in the same metadata
        Table(
            "tenants",
            Base.metadata,
            Column("id", String(36), primary_key=True),
            schema=None
        )

    # Create all tables including the mock tenants table
    Base.metadata.create_all(engine)

    session = session_factory.get_session_maker()()
    try:
        yield session
        session.rollback()
    finally:
        session.close()

    # Drop tables after test
    Base.metadata.drop_all(engine)
