# 주말여행 백엔드 (FastAPI)

처음 한 번 (PowerShell, 프로젝트 폴더에서):

```powershell
py -3.13 -m venv backend/.venv
```

```powershell
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.txt
```

실행:

```powershell
backend/.venv/Scripts/python.exe -m uvicorn app.main:app --app-dir backend --port 8000 --reload
```

프론트는 다른 창에서 `npm run dev`. API 문서: http://localhost:8000/docs
