from fastapi import FastAPI,HTTPException
from itertools import count
from app.schemas import TaskInput,TaskRead
app=FastAPI(title="Task Manager API")
tasks={}
ids=count(1)
path="/api/v1/tasks"
@app.get(path)
def listing()->list[TaskRead]:return list(tasks.values())
@app.get(path+"/{task_id}")
def read(task_id:int)->TaskRead:
 if task_id not in tasks:raise HTTPException(404,"Task not found")
 return tasks[task_id]
@app.post(path,status_code=201)
def create(data:TaskInput)->TaskRead:
 key=next(ids)
 tasks[key]=TaskRead(id=key,**data.model_dump())
 return tasks[key]
@app.put(path+"/{task_id}")
def update(task_id:int,data:TaskInput)->TaskRead:
 read(task_id)
 tasks[task_id]=TaskRead(id=task_id,**data.model_dump())
 return tasks[task_id]
@app.delete(path+"/{task_id}",status_code=204)
def delete(task_id:int):
 read(task_id)
 del tasks[task_id]
