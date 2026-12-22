from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.errors import ApiError
from app.routers import tours

app = FastAPI(title="주말여행 API")
app.include_router(tours.router)


@app.exception_handler(ApiError)
async def on_api_error(_: Request, error: ApiError):
    return JSONResponse(status_code=error.status, content={"code": error.code, "message": error.message})
