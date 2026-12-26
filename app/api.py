from typing import Literal

from fastapi import APIRouter, Depends

from app import repositories as repo
from app import schemas as s
from app import services as svc
from app.db import session
from app.models import Comment, Project, Task

router = APIRouter(prefix="/api/v1")
db_dep = Depends(session)
actor = Depends(svc.get_current_user)
current_project = Depends(svc.project)
current_task = Depends(svc.task)
paging = Depends(svc.pagination)


@router.post("/projects", status_code=201, response_model=s.ProjectRead)
async def create_project(data: s.ProjectInput, user=actor, db=db_dep):
    return await repo.save(db, Project(**data.model_dump(), owner_id=user.id))


@router.get("/projects", response_model=s.Page[s.ProjectRead])
async def projects(user=actor, params=paging, db=db_dep):
    return await repo.projects(db, svc.visible(user), params)


@router.get("/projects/{project_id}", response_model=s.ProjectRead)
async def read_project(obj=current_project):
    return obj


@router.put("/projects/{project_id}", response_model=s.ProjectRead)
async def edit_project(data: s.ProjectInput, obj=current_project, db=db_dep):
    obj.name, obj.description = data.name, data.description
    return await repo.save(db, obj)


@router.delete("/projects/{project_id}", status_code=204)
async def remove_project(obj=current_project, db=db_dep):
    await repo.delete(db, obj)


@router.post("/projects/{project_id}/tasks", status_code=201, response_model=s.TaskRead)
@router.post("/tasks", status_code=201, response_model=s.TaskRead)
async def create_task(data: s.TaskInput, obj=current_project, db=db_dep):
    return await svc.write_task(db, Task(project_id=obj.id), data)


@router.get("/tasks", response_model=s.Page[s.TaskRead])
async def tasks(
    status: s.Status | None = None,
    project_id: int | None = None,
    tag: str | None = None,
    sort_by: Literal["created_at", "title", "status", "id"] = "created_at",
    order: Literal["asc", "desc"] = "asc",
    params=paging,
    user=actor,
    db=db_dep,
):
    return await repo.tasks(
        db, svc.visible(user), status, project_id, tag, sort_by, order, params
    )


@router.get("/tasks/{task_id}", response_model=s.TaskRead)
async def read_task(obj=current_task):
    return obj


@router.put("/tasks/{task_id}", response_model=s.TaskRead)
async def edit_task(data: s.TaskInput, obj=current_task, db=db_dep):
    return await svc.write_task(db, obj, data)


@router.delete("/tasks/{task_id}", status_code=204)
async def remove_task(obj=current_task, db=db_dep):
    await repo.delete(db, obj)


@router.post("/tasks/{task_id}/comments", status_code=201, response_model=s.CommentRead)
async def comment(data: s.CommentInput, obj=current_task, user=actor, db=db_dep):
    return await repo.save(db, Comment(task_id=obj.id, user_id=user.id, text=data.text))


@router.get("/tasks/{task_id}/comments", response_model=s.Page[s.CommentRead])
async def comments(obj=current_task, params=paging, db=db_dep):
    return await repo.comments(db, obj.id, params)
