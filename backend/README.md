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

## 관리자

`/docs` 에서 `/api/admin/...` 을 호출할 때 `X-Admin-Key` 에 `.env` 의 `ADMIN_KEY` 를 넣습니다.

## 테스트

```powershell
backend/.venv/Scripts/python.exe -m unittest discover -s backend/tests
```
