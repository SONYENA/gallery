import os
import tempfile

os.environ["JWT_SECRET_KEY"] = "test-secret-key-that-is-long-enough-0123456789"
# 실제 MySQL에 접속하지 않는다. 테스트는 아래의 메모리 SQLite를 사용한다.
os.environ["DB_USER"] = "test"
os.environ["DB_PASSWORD"] = "test"
# 업로드 파일은 테스트용 임시 폴더에 저장한다.
os.environ["MEDIA_DIR"] = tempfile.mkdtemp(prefix="gallery-test-media-")
# 백그라운드 작업은 테스트에서 직접 호출한다.
os.environ["RUN_BACKGROUND_JOBS"] = "false"
# .env에 진짜 Gemini 키가 있어도 테스트에서는 절대 부르지 않는다 (사용량). 필요한 테스트가 가짜로 채운다.
os.environ["GEMINI_API_KEY"] = ""
os.environ["GEMINI_MODEL"] = ""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from core.database import Base, get_db
from main import app


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )

    # SQLite는 기본적으로 외래키를 검사하지 않는다. MySQL처럼 CASCADE 등이 동작하도록 켠다.
    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine, expire_on_commit=False)() as session:
        yield session
    engine.dispose()


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()
