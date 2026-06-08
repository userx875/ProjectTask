"""Tests for registration, login, refresh, and protected-route access."""
from __future__ import annotations

API = "/api/v1"


async def test_register_returns_user_without_password(client):
    resp = await client.post(
        f"{API}/auth/register",
        json={"email": "a@example.com", "password": "supersecret1"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["email"] == "a@example.com"
    assert body["role"] == "user"
    assert "hashed_password" not in body


async def test_duplicate_email_conflicts(client):
    payload = {"email": "dup@example.com", "password": "supersecret1"}
    await client.post(f"{API}/auth/register", json=payload)
    resp = await client.post(f"{API}/auth/register", json=payload)
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "conflict"


async def test_login_and_access_protected_route(client):
    await client.post(
        f"{API}/auth/register",
        json={"email": "b@example.com", "password": "supersecret1"},
    )
    login = await client.post(
        f"{API}/auth/login",
        json={"email": "b@example.com", "password": "supersecret1"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    me = await client.get(
        f"{API}/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert me.status_code == 200
    assert me.json()["email"] == "b@example.com"


async def test_protected_route_requires_token(client):
    resp = await client.get(f"{API}/users/me")
    assert resp.status_code == 401


async def test_login_wrong_password_unauthorized(client):
    await client.post(
        f"{API}/auth/register",
        json={"email": "c@example.com", "password": "supersecret1"},
    )
    resp = await client.post(
        f"{API}/auth/login",
        json={"email": "c@example.com", "password": "wrongpassword"},
    )
    assert resp.status_code == 401


async def test_refresh_issues_new_tokens(client):
    await client.post(
        f"{API}/auth/register",
        json={"email": "d@example.com", "password": "supersecret1"},
    )
    login = await client.post(
        f"{API}/auth/login",
        json={"email": "d@example.com", "password": "supersecret1"},
    )
    refresh_token = login.json()["refresh_token"]
    resp = await client.post(
        f"{API}/auth/refresh", json={"refresh_token": refresh_token}
    )
    assert resp.status_code == 200
    assert "access_token" in resp.json()


async def test_refresh_rejects_access_token(client):
    await client.post(
        f"{API}/auth/register",
        json={"email": "e@example.com", "password": "supersecret1"},
    )
    login = await client.post(
        f"{API}/auth/login",
        json={"email": "e@example.com", "password": "supersecret1"},
    )
    access = login.json()["access_token"]
    resp = await client.post(f"{API}/auth/refresh", json={"refresh_token": access})
    assert resp.status_code == 401


async def test_validation_error_envelope(client):
    resp = await client.post(
        f"{API}/auth/register", json={"email": "not-an-email", "password": "x"}
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "validation_error"
