from pathlib import Path

from sqlalchemy import func, select

from app.config import settings
from app.models import Attachment, Comment, Project, Tag, Task


async def paginate(db, stmt, params):
    page, size = params
    total = await db.scalar(
        select(func.count()).select_from(stmt.order_by(None).subquery())
    )
    rows = await db.scalars(stmt.limit(size).offset((page - 1) * size))
    return dict(
        items=rows.all(),
        total=total,
        page=page,
        size=size,
        pages=(total + size - 1) // size,
    )


async def save(db, obj):
    db.add(obj)
    await db.commit()
    await db.refresh(obj)
    return obj


async def projects(db, scope, params):
    return await paginate(db, select(Project).where(scope).order_by(Project.id), params)


async def comments(db, key, params):
    return await paginate(
        db, select(Comment).where(Comment.task_id == key).order_by(Comment.id), params
    )


async def delete(db, obj):
    stmt = select(Attachment.file_path)
    if isinstance(obj, Task):
        stmt = stmt.where(Attachment.task_id == obj.id)
    else:
        stmt = stmt.join(Task).where(Task.project_id == obj.id)
    files = list(await db.scalars(stmt))
    await db.delete(obj)
    await db.commit()
    for name in files:
        (Path(settings.upload_dir) / name).unlink(missing_ok=True)


async def tasks(db, scope, status, project_id, tag, sort_by, order, params):
    stmt = select(Task).join(Project).where(scope)
    if status:
        stmt = stmt.where(Task.status == status)
    if project_id is not None:
        stmt = stmt.where(Task.project_id == project_id)
    if tag:
        stmt = stmt.where(Task.tags.any(Tag.name == tag))
    column = getattr(Task, sort_by)
    return await paginate(
        db, stmt.order_by(column.desc() if order == "desc" else column, Task.id), params
    )
