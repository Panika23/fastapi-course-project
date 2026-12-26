from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException

from app.api import router
from app.auth import router as auth_router
from app.files import router as files_router

app = FastAPI(title="Task Manager API")
app.include_router(router)

app.include_router(auth_router)

app.include_router(files_router)


def error(status, message, details=None):
    code = {
        401: "unauthorized",
        403: "forbidden",
        404: "not_found",
        409: "conflict",
        422: "validation_error",
        500: "internal_error",
    }.get(status, "request_error")
    return JSONResponse(
        {"error": {"code": code, "message": message, "details": details or []}},
        status_code=status,
    )


@app.exception_handler(HTTPException)
async def http_error(request, exc):
    return error(exc.status_code, exc.detail)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return error(
        422,
        "Invalid input",
        [
            {"field": ".".join(map(str, e["loc"])), "message": e["msg"]}
            for e in exc.errors()
        ],
    )


@app.exception_handler(IntegrityError)
async def conflict(request, exc):
    return error(409, "Conflicting record")


@app.exception_handler(Exception)
async def unexpected(request, exc):
    return error(500, "Internal server error")


@app.get("/health")
async def health():
    return {"status": "ok"}
