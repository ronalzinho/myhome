"""Cloudflare Workers 진입점. 배포 폴더를 만들 때 build.py 가 backend/app 을 옆에 복사한다."""

from workers import asgi

from app.main import app

Default = asgi.entrypoint(app)
