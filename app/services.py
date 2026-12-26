from fastapi import Depends, HTTPException, Query
from sqlalchemy import func, select

from app.db import session
from app.models import Project, Tag, Task, User
from app.schemas import TaskInput


async def get_current_user(db=Depends(session)):
    user = await db.get(User, 1)
    if not user:
        user = User(name="Demo", email="demo@example.org")
        db.add(user)
        await db.commit()
    return user


def visible(user):
    return Project.owner_id == user.id


async def project(project_id: int, db=Depends(session), user=Depends(get_current_user)):
    obj = await db.get(Project, project_id)
    if not obj:
        raise HTTPException(404, "Project not found")
    if obj.owner_id != user.id:
        raise HTTPException(403, "Forbidden")
    return obj


async def task(task_id: int, db=Depends(session), user=Depends(get_current_user)):
    obj = await db.get(Task, task_id)
    if not obj:
        raise HTTPException(404, "Task not found")
    await project(obj.project_id, db, user)
    return obj


def pagination(page: int = Query(1, ge=1), size: int = Query(10, ge=1, le=100)):
    return page, size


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


async def write_task(db, obj, data: TaskInput):
    for key, value in data.model_dump(exclude={"tags"}).items():
        setattr(obj, key, value)
    names = set(data.tags)
    tags = list(await db.scalars(select(Tag).where(Tag.name.in_(names))))
    obj.tags = tags + [Tag(name=n) for n in sorted(names - {t.name for t in tags})]
    return await save(db, obj)
