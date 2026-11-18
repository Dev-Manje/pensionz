"""My tasks — what is waiting for the signed-in person (staff, principal officers and members alike)."""
from datetime import date

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.identity import User
from app.services import tasks

router = APIRouter(prefix="/me", tags=["tasks"])


class TaskOut(BaseModel):
    id: str
    kind: str
    # Heading the task is listed under: "Money received", an employer's name, "Your requests"…
    group: str
    title: str
    detail: str
    # Screen that does it.
    link: str
    action: str
    # action: something to do; waiting: with someone else; info: nothing to do.
    state: str
    date: date | None


@router.get("/tasks", response_model=list[TaskOut])
def my_tasks(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[dict]:
    return tasks.tasks_for(db, user)
