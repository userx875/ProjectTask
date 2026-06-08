"""Tests for task CRUD and ownership isolation."""
from __future__ import annotations

API = "/api/v1"


async def _login(client, email: str) -> str:
    await client.post(
        f"{API}/auth/register", json={"email": email, "password": "supersecret1"}
    )
    resp = await client.post(
        f"{API}/auth/login", json={"email": email, "password": "supersecret1"}
    )
    return resp.json()["access_token"]


def _hdr(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_task_crud_lifecycle(client):
    tok = await _login(client, "crud@example.com")

    # create
    created = await client.post(
        f"{API}/tasks",
        json={"title": "Write report", "description": "Q2 numbers"},
        headers=_hdr(tok),
    )
    assert created.status_code == 201
    task = created.json()
    assert task["title"] == "Write report"
    assert task["status"] == "todo"
    task_id = task["id"]

    # read
    got = await client.get(f"{API}/tasks/{task_id}", headers=_hdr(tok))
    assert got.status_code == 200

    # update
    updated = await client.put(
        f"{API}/tasks/{task_id}",
        json={"status": "done"},
        headers=_hdr(tok),
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "done"

    # list
    listing = await client.get(f"{API}/tasks", headers=_hdr(tok))
    assert listing.status_code == 200
    assert len(listing.json()) == 1

    # delete
    deleted = await client.delete(f"{API}/tasks/{task_id}", headers=_hdr(tok))
    assert deleted.status_code == 204

    gone = await client.get(f"{API}/tasks/{task_id}", headers=_hdr(tok))
    assert gone.status_code == 404


async def test_user_cannot_access_others_task(client):
    tok_a = await _login(client, "alice@example.com")
    tok_b = await _login(client, "bob@example.com")

    created = await client.post(
        f"{API}/tasks", json={"title": "alice secret"}, headers=_hdr(tok_a)
    )
    task_id = created.json()["id"]

    # bob cannot read alice's task
    resp = await client.get(f"{API}/tasks/{task_id}", headers=_hdr(tok_b))
    assert resp.status_code == 403

    # bob's list does not include alice's task
    listing = await client.get(f"{API}/tasks", headers=_hdr(tok_b))
    assert listing.json() == []


async def test_create_task_validation(client):
    tok = await _login(client, "val@example.com")
    resp = await client.post(
        f"{API}/tasks", json={"title": ""}, headers=_hdr(tok)
    )
    assert resp.status_code == 422
