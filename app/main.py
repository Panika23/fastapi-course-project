from fastapi import FastAPI

from app.api import router
from app.auth import router as auth_router
from app.files import router as files_router

app = FastAPI(title="Task Manager API")
app.include_router(router)

app.include_router(auth_router)

app.include_router(files_router)
