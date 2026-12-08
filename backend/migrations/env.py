from logging.config import fileConfig

from alembic import context

from core.database import Base, engine

# 테이블을 가진 앱의 models를 모두 불러와야 Alembic이 변경을 감지한다.
# 새 앱에 models.py를 만들면 여기에 한 줄 추가한다.
import artworks.models  # noqa: F401, E402
import blocks.models  # noqa: F401, E402
import comments.models  # noqa: F401, E402
import exhibitions.models  # noqa: F401, E402
import follows.models  # noqa: F401, E402
import guestbook.models  # noqa: F401, E402
import likes.models  # noqa: F401, E402
import login.models  # noqa: F401, E402
import music.models  # noqa: F401, E402
import notifications.models  # noqa: F401, E402
import search.models  # noqa: F401, E402
import uploads.models  # noqa: F401, E402
import users.models  # noqa: F401, E402

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations() -> None:
    # DB 접속 정보는 alembic.ini가 아니라 앱과 같은 .env 설정을 사용한다.
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_server_default=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("오프라인(--sql) 모드는 지원하지 않습니다.")
run_migrations()
