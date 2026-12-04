import asyncio
import contextlib
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from core import jobs
from core.config import get_settings
from core.exceptions import register_exception_handlers
from core.storage import get_storage
from artworks.router import router as artworks_router
from exhibitions.router import router as exhibitions_router
from blocks.router import router as blocks_router
from comments.router import router as comments_router
from follows.router import router as follows_router
from guestbook.router import router as guestbook_router
from home.router import router as home_router
from likes.router import router as likes_router
from login.router import router as login_router
from music.router import router as music_router
from notifications.router import router as notifications_router
from places.router import router as places_router
from recommendations.router import router as recommendations_router
from search.router import router as search_router
from signup.router import router as signup_router
from uploads.router import router as uploads_router
from users.router import router as users_router

@contextlib.asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    # 오픈 예약 전시를 정해진 시각에 열고, 하루 전 알림을 보낸다.
    task = asyncio.create_task(jobs.run_forever()) if get_settings().run_background_jobs else None
    yield
    if task is not None:
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task


app = FastAPI(
    title="Gallery API",
    version="0.1.0",
    swagger_ui_parameters={"persistAuthorization": True},
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_exception_handlers(app)

app.include_router(signup_router, prefix="/api/v1")
app.include_router(login_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
app.include_router(home_router, prefix="/api/v1")
app.include_router(search_router, prefix="/api/v1")
app.include_router(recommendations_router, prefix="/api/v1")
app.include_router(follows_router, prefix="/api/v1")
app.include_router(uploads_router, prefix="/api/v1")
app.include_router(places_router, prefix="/api/v1")
app.include_router(music_router, prefix="/api/v1")
app.include_router(exhibitions_router, prefix="/api/v1")
app.include_router(artworks_router, prefix="/api/v1")
app.include_router(blocks_router, prefix="/api/v1")
app.include_router(likes_router, prefix="/api/v1")
app.include_router(guestbook_router, prefix="/api/v1")
app.include_router(comments_router, prefix="/api/v1")
app.include_router(notifications_router, prefix="/api/v1")

# 업로드한 이미지 제공 (로컬 저장소를 쓸 때)
app.mount("/media", StaticFiles(directory=get_storage().root), name="media")


@app.get("/health", tags=["시스템"], summary="서버 상태 확인")
def health() -> dict[str, str]:
    return {"status": "ok"}
