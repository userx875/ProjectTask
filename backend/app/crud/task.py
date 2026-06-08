"""Database access functions for tasks."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.task import Task
from backend.app.schemas.task import TaskCreate, TaskUpdate


async def get_by_id(db: AsyncSession, task_id: int) -> Task | None:
    return await db.get(Task, task_id)


async def list_tasks(
    db: AsyncSession,
    *,
    owner_id: int | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Task]:
    """List tasks, optionally scoped to a single owner (None = all, for admins)."""
    stmt = select(Task).order_by(Task.id.desc()).offset(skip).limit(limit)
    if owner_id is not None:
        stmt = stmt.where(Task.owner_id == owner_id)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def create_task(db: AsyncSession, data: TaskCreate, owner_id: int) -> Task:
    task = Task(
        title=data.title,
        description=data.description,
        status=data.status,
        owner_id=owner_id,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    return task


async def update_task(db: AsyncSession, task: Task, data: TaskUpdate) -> Task:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    await db.commit()
    await db.refresh(task)
    return task


async def delete_task(db: AsyncSession, task: Task) -> None:
    await db.delete(task)
    await db.commit()
