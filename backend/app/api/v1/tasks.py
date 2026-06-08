"""Task CRUD endpoints with Redis caching and ownership/admin enforcement."""
from __future__ import annotations

from fastapi import APIRouter, Query, status

from backend.app.api.deps import CurrentUser, DbSession
from backend.app.core.cache import cache_delete_prefix, cache_get, cache_set
from backend.app.core.errors import ForbiddenError, NotFoundError
from backend.app.crud import task as task_crud
from backend.app.models.task import Task
from backend.app.models.user import Role, User
from backend.app.schemas.task import TaskCreate, TaskRead, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["Tasks"])


def _cache_prefix(user: User) -> str:
    """Cache namespace. Admins get a distinct namespace (they see all tasks)."""
    return f"tasks:{user.role.value}:{user.id}:"


async def _get_owned_task(db, task_id: int, user: User) -> Task:
    """Fetch a task and enforce that the user may access it."""
    task = await task_crud.get_by_id(db, task_id)
    if task is None:
        raise NotFoundError("Task not found")
    if user.role != Role.admin and task.owner_id != user.id:
        raise ForbiddenError("You do not have access to this task")
    return task


@router.get("", response_model=list[TaskRead], summary="List tasks")
async def list_tasks(
    db: DbSession,
    current_user: CurrentUser,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
) -> list[TaskRead]:
    """List tasks. Regular users see only their own; admins see all."""
    cache_key = f"{_cache_prefix(current_user)}list:{skip}:{limit}"
    cached = await cache_get(cache_key)
    if cached is not None:
        return [TaskRead.model_validate(item) for item in cached]

    owner_id = None if current_user.role == Role.admin else current_user.id
    tasks = await task_crud.list_tasks(db, owner_id=owner_id, skip=skip, limit=limit)
    result = [TaskRead.model_validate(t) for t in tasks]
    await cache_set(cache_key, [r.model_dump(mode="json") for r in result])
    return result


@router.post(
    "",
    response_model=TaskRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a task",
)
async def create_task(
    data: TaskCreate, db: DbSession, current_user: CurrentUser
) -> TaskRead:
    task = await task_crud.create_task(db, data, owner_id=current_user.id)
    await cache_delete_prefix(_cache_prefix(current_user))
    return TaskRead.model_validate(task)


@router.get("/{task_id}", response_model=TaskRead, summary="Get a single task")
async def get_task(
    task_id: int, db: DbSession, current_user: CurrentUser
) -> TaskRead:
    task = await _get_owned_task(db, task_id, current_user)
    return TaskRead.model_validate(task)


@router.put("/{task_id}", response_model=TaskRead, summary="Update a task")
async def update_task(
    task_id: int, data: TaskUpdate, db: DbSession, current_user: CurrentUser
) -> TaskRead:
    task = await _get_owned_task(db, task_id, current_user)
    task = await task_crud.update_task(db, task, data)
    await cache_delete_prefix(_cache_prefix(current_user))
    return TaskRead.model_validate(task)


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a task",
)
async def delete_task(
    task_id: int, db: DbSession, current_user: CurrentUser
) -> None:
    task = await _get_owned_task(db, task_id, current_user)
    await task_crud.delete_task(db, task)
    await cache_delete_prefix(_cache_prefix(current_user))
