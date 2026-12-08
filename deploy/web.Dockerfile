# 프론트 화면을 빌드해서 Caddy(웹 서버 + HTTPS)로 내보내요.
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# 카카오 지도 JavaScript 키 (배포 주소를 카카오 개발자센터 Web 도메인에 등록해야 해요)
ARG VITE_KAKAO_MAP_KEY=
ENV VITE_KAKAO_MAP_KEY=$VITE_KAKAO_MAP_KEY
RUN npm run build

FROM caddy:2-alpine
COPY deploy/Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/dist /srv/www
