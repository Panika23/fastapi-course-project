from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)
]
Status = Literal["todo", "in_progress", "done"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProjectInput(Input):
    name: Name
    description: str | None = None


class ProjectRead(ProjectInput):
    id: int
    owner_id: int


class TaskInput(Input):
    title: Name
    description: str | None = None
    status: Status = "todo"
    tags: list[Name] = Field(default_factory=list, max_length=20)


class TagRead(BaseModel):
    name: str


class TaskRead(BaseModel):
    id: int
    title: str
    description: str | None
    status: Status
    project_id: int | None
    created_at: datetime
    tags: list[TagRead]


class CommentInput(Input):
    text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)
    ]


class CommentRead(CommentInput):
    id: int
    task_id: int
    user_id: int


class Page[T](BaseModel):
    items: list[T]
    page: int
    size: int
    total: int
    pages: int
