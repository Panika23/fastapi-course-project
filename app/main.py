from sqlalchemy import select
from fastapi import FastAPI, Depends, HTTPException
from app.db import Base, engine, session
from app.models import Task
from app.schemas import TaskInput, TaskRead

app = FastAPI(title="Task Manager API")
path = "/api/v1/tasks"


@app.get(path, response_model=list[TaskRead])
async def listing(db=Depends(session)):
    return (await db.scalars(select(Task))).all()


@app.get(path + "/{task_id}", response_model=TaskRead)
async def read(task_id: int, db=Depends(session)):
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(404, "Task not found")
    return task


@app.post(path, status_code=201, response_model=TaskRead)
async def create(data: TaskInput, db=Depends(session)):
    task = Task(**data.model_dump())
    db.add(task)
    await db.commit()
    return task


@app.put(path + "/{task_id}", response_model=TaskRead)
async def update(task_id: int, data: TaskInput, db=Depends(session)):
    task = await read(task_id, db)
    for k, v in data.model_dump().items():
        setattr(task, k, v)
    await db.commit()
    return task


@app.delete(path + "/{task_id}", status_code=204)
async def delete(task_id: int, db=Depends(session)):
    await db.delete(await read(task_id, db))
    await db.commit()


@app.on_event("startup")
async def initialize():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
