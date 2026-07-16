import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app import models
from app.utils.audit import log_action, verify_audit_trail

# Setup in-memory SQLite database for testing
DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="function")
def db_session():
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)

def test_tamper_evident_audit_log(db_session):
    # 1. Add some initial audit logs
    log1 = log_action(db_session, action="TEST_ACTION_1", user_id=1, ip_address="127.0.0.1", metadata_json={"item": "apple"})
    log2 = log_action(db_session, action="TEST_ACTION_2", user_id=2, ip_address="127.0.0.1", metadata_json={"item": "banana"})
    log3 = log_action(db_session, action="TEST_ACTION_3", user_id=1, ip_address="192.168.1.1", metadata_json={"item": "orange"})

    # Check chain has valid links
    assert log1.chain_hash != "PENDING"
    assert log2.chain_hash != "PENDING"
    assert log3.chain_hash != "PENDING"

    # 2. Verify audit trail is valid initially
    is_valid, corrupted_ids = verify_audit_trail(db_session)
    assert is_valid is True
    assert len(corrupted_ids) == 0

    # 3. Alter log2 metadata manually (simulate tampering)
    log2.metadata_json = {"item": "tampered_banana"}
    db_session.commit()

    # 4. Verify audit trail again and expect a failure
    is_valid, corrupted_ids = verify_audit_trail(db_session)
    assert is_valid is False
    assert log2.id in corrupted_ids
    print(f"Tampered ID found successfully: {corrupted_ids}")
