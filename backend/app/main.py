from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import config
from app.db import store
from app.errors import ApiError
from app.routers import admin, reviews, tours

app = FastAPI(title="주말여행 API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "X-Admin-Key"],
)
app.include_router(tours.router)
app.include_router(reviews.router)
app.include_router(admin.router)


@app.get("/api/status")
def status():
    return {"storage": store.name}


@app.exception_handler(ApiError)
async def on_api_error(_: Request, error: ApiError):
    return JSONResponse(status_code=error.status, content={"code": error.code, "message": error.message})


@app.exception_handler(RequestValidationError)
async def on_bad_request(_: Request, __: RequestValidationError):
    return JSONResponse(status_code=400, content={"code": "BAD_REQUEST", "message": "요청 값을 확인해 주세요."})
