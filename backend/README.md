# 주말여행 백엔드 (FastAPI)

## 설치 (처음 한 번, 프로젝트 폴더에서)

```powershell
py -3.13 -m venv backend/.venv
```

```powershell
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
```

## 실행

```powershell
backend/.venv/Scripts/python.exe -m uvicorn app.main:app --app-dir backend --port 8000 --reload
```

API 문서: http://localhost:8000/docs · 저장소 확인: http://localhost:8000/api/status

## Supabase 연결

설정이 없으면 **임시 저장소(memory)** 로 동작하고, 서버를 끄면 후기가 사라집니다.

1. https://supabase.com/dashboard 에서 새 프로젝트를 만듭니다.
2. SQL Editor에 `backend/sql/schema.sql` 전체를 붙여 넣고 한 번 실행합니다.
3. 프로젝트의 URL과 secret key를 `backend/.env` 의 `SUPABASE_URL`, `SUPABASE_SECRET_KEY` 에 넣습니다. 공개(publishable/anon) 키가 아닙니다.
4. 샘플 여행지 12곳을 넣습니다.

```powershell
backend/.venv/Scripts/python.exe backend/scripts/seed_mock.py
```

5. 서버를 껐다가 다시 켭니다. (`.env` 변경은 자동으로 반영되지 않습니다)

## 관광공사 실제 데이터

Supabase 와 `TOUR_API_KEY` 가 설정된 상태에서 실행합니다. 지역·분류마다 20곳을 가져옵니다(API 28번 호출).

```powershell
backend/.venv/Scripts/python.exe backend/scripts/sync_tours.py
```

소개글·운영 시간·사진 같은 상세 정보는 상세 화면을 처음 열 때 가져와 저장하고 7일 뒤 다시 가져옵니다. 무장애 정보는 `무장애 여행정보` 활용신청을 따로 해야 나옵니다.

## CORS

`.env` 의 `ALLOWED_ORIGINS` 에 적은 주소의 화면만 서버를 직접 부를 수 있습니다.

## 관리자

`/docs` 에서 `/api/admin/...` 을 호출할 때 `X-Admin-Key` 에 `.env` 의 `ADMIN_KEY` 를 넣습니다.

## 테스트

```powershell
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests
```

## Cloudflare Workers 배포

```powershell
backend/.venv/Scripts/python.exe backend/worker/deploy.py
```

- 처음에는 브라우저에서 Cloudflare 접근을 허용해야 합니다. 비밀값은 `.env` 에서 읽어 올립니다.
- Workers 에는 소켓, 스레드, scrypt 가 없어 `app/runtime.py` 가 대신 처리합니다.
- Pages 는 `frontend/functions/api/[[path]].js` 가 서비스 바인딩 `API` 로 Worker 에 요청을 넘깁니다.
