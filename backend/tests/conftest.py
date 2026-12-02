import os
import tempfile

os.environ["JWT_SECRET_KEY"] = "test-secret-key-that-is-long-enough-0123456789"
# 실제 MySQL에 접속하지 않는다. 테스트는 아래의 메모리 SQLite를 사용한다.
os.environ["DB_USER"] = "test"
os.environ["DB_PASSWORD"] = "test"
# 업로드 파일은 테스트용 임시 폴더에 저장한다.
os.environ["MEDIA_DIR"] = tempfile.mkdtemp(prefix="gallery-test-media-")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from core.database import Base, get_db
from main import app


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as session:
        yield session
    engine.dispose()


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()
