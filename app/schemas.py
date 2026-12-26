from pydantic import BaseModel, Field, ConfigDict


class TaskInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    title: str = Field(min_length=1, max_length=150)
    description: str | None = None

    status: str = "todo"


class TaskRead(TaskInput):
    id: int
