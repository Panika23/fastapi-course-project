import logging
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import select

from app import services as svc
from app.config import settings
from app.db import session
from app.models import Attachment
from app.repositories import paginate
from app.schemas import Page

router = APIRouter(prefix="/api/v1", tags=["Files"])


class Metadata(BaseModel):
    id: int
    task_id: int
    user_id: int
    filename: str
    content_type: str
    size: int
    created_at: datetime


def audit(key, size):
    logging.getLogger("uvicorn.error").info("Attachment %d saved (%d bytes)", key, size)


def validate(file, body):
    name = Path(file.filename or "").name
    if len(body) > 5242880:
        raise HTTPException(413, "Limit is 5 MiB")
    allowed = {
        ".txt": ("text/plain", b""),
        ".pdf": ("application/pdf", b"%PDF-"),
        ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    }
    mime, magic = allowed.get(Path(name).suffix.lower(), ("", b""))
    if (
        not body
        or not mime
        or mime != file.content_type
        or not body.startswith(magic)
        or len(name) > 200
        or any(ord(c) < 32 for c in name)
    ):
        raise HTTPException(415, "Expected TXT, PDF or PNG")
    if mime == "text/plain":
        try:
            body.decode()
        except UnicodeError:
            raise HTTPException(415, "Expected UTF-8")
    return name


@router.post("/tasks/{task_id}/attachments", response_model=Metadata, status_code=201)
async def upload(
    file: UploadFile,
    background: BackgroundTasks,
    obj=Depends(svc.task),
    user=Depends(svc.get_current_user),
    db=Depends(session),
):
    body = await file.read(5242881)
    name = validate(file, body)
    root = Path(settings.upload_dir)
    root.mkdir(exist_ok=True, parents=True)
    path = root / uuid4().hex
    row = Attachment(
        filename=name,
        file_path=path.name,
        content_type=file.content_type,
        size=len(body),
        task_id=obj.id,
        user_id=user.id,
    )
    try:
        path.write_bytes(body)
        db.add(row)
        await db.flush()
        await db.refresh(row)
        await db.commit()
    except Exception:
        path.unlink(missing_ok=True)
        raise
    background.add_task(audit, row.id, row.size)
    return row


@router.get("/tasks/{task_id}/attachments", response_model=Page[Metadata])
async def listing(
    obj=Depends(svc.task), params=Depends(svc.pagination), db=Depends(session)
):
    return await paginate(
        db,
        select(Attachment).where(Attachment.task_id == obj.id).order_by(Attachment.id),
        params,
    )


async def attachment(
    attachment_id: int, user=Depends(svc.get_current_user), db=Depends(session)
):
    row = await db.get(Attachment, attachment_id)
    if not row:
        raise HTTPException(404, "Attachment not found")
    await svc.task(row.task_id, db, user)
    return row


@router.get("/attachments/{attachment_id}")
async def download(row=Depends(attachment)):
    return FileResponse(
        Path(settings.upload_dir) / row.file_path,
        media_type=row.content_type,
        filename=row.filename,
    )


@router.delete("/attachments/{attachment_id}", status_code=204)
async def remove(row=Depends(attachment), db=Depends(session)):
    await db.delete(row)
    await db.commit()
    (Path(settings.upload_dir) / row.file_path).unlink(missing_ok=True)
