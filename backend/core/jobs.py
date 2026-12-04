"""서버가 켜져 있는 동안 주기적으로 도는 작업."""

import asyncio
import logging

from core.database import SessionLocal

logger = logging.getLogger(__name__)
INTERVAL_SECONDS = 30


def _run_once() -> None:
    # 순환 import를 피하려고 여기서 불러온다.
    from exhibitions.opening import run_due
    from likes.service import cleanup_presence

    with SessionLocal() as db:
        result = run_due(db)
        cleanup_presence(db)
    if any(result.values()):
        logger.info("오픈 예약 처리: %s", result)


async def run_forever() -> None:
    while True:
        try:
            await asyncio.to_thread(_run_once)
        except Exception:
            # 한 번 실패해도 다음 주기에 다시 시도한다.
            logger.exception("백그라운드 작업 실패")
        await asyncio.sleep(INTERVAL_SECONDS)
