FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN useradd --create-home appuser && mkdir media && chown appuser media
USER appuser

# 업로드 이미지 (컨테이너를 지워도 남도록 볼륨으로 연결)
VOLUME /srv/media
EXPOSE 8000

# 서버를 켜기 전에 DB 구조를 최신으로 맞춘다.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn main:app --host 0.0.0.0 --port 8000"]
