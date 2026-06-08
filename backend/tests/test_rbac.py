"""Tests for role-based access control."""
from __future__ import annotations

from sqlalchemy import update

from backend.app.db.session import get_db
from backend.app.models.user import Role, User

API = "/api/v1"


async def _promote_to_admin(client, email: str) -> None:
    """Flip a user's role directly in the DB via the overridden session."""
    override = client._transport.app.dependency_overrides[get_db]
    agen = override()
    db = await agen.__anext__()
    try:
        await db.execute(
            update(User).where(User.email == email).values(role=Role.admin)
        )
        await db.commit()
    finally:
        await agen.aclose()


async def test_non_admin_cannot_list_users(client):
    login = await client.post(
        f"{API}/auth/register",
        json={"email": "user1@example.com", "password": "supersecret1"},
    )
    assert login.status_code == 201
    tok = (
        await client.post(
            f"{API}/auth/login",
            json={"email": "user1@example.com", "password": "supersecret1"},
        )
    ).json()["access_token"]

    resp = await client.get(
        f"{API}/users", headers={"Authorization": f"Bearer {tok}"}
    )
    assert resp.status_code == 403
    assert resp.json()["error"]["code"] == "forbidden"


async def test_admin_can_list_users(client):
    await client.post(
        f"{API}/auth/register",
        json={"email": "admin@example.com", "password": "supersecret1"},
    )
    await _promote_to_admin(client, "admin@example.com")
    tok = (
        await client.post(
            f"{API}/auth/login",
            json={"email": "admin@example.com", "password": "supersecret1"},
        )
    ).json()["access_token"]

    resp = await client.get(
        f"{API}/users", headers={"Authorization": f"Bearer {tok}"}
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


async def test_admin_sees_all_tasks(client):
    # user creates a task
    await client.post(
        f"{API}/auth/register",
        json={"email": "owner@example.com", "password": "supersecret1"},
    )
    owner_tok = (
        await client.post(
            f"{API}/auth/login",
            json={"email": "owner@example.com", "password": "supersecret1"},
        )
    ).json()["access_token"]
    await client.post(
        f"{API}/tasks",
        json={"title": "owned task"},
        headers={"Authorization": f"Bearer {owner_tok}"},
    )

    # admin lists tasks and sees the other user's task
    await client.post(
        f"{API}/auth/register",
        json={"email": "boss@example.com", "password": "supersecret1"},
    )
    await _promote_to_admin(client, "boss@example.com")
    admin_tok = (
        await client.post(
            f"{API}/auth/login",
            json={"email": "boss@example.com", "password": "supersecret1"},
        )
    ).json()["access_token"]
    resp = await client.get(
        f"{API}/tasks", headers={"Authorization": f"Bearer {admin_tok}"}
    )
    assert resp.status_code == 200
    titles = [t["title"] for t in resp.json()]
    assert "owned task" in titles
