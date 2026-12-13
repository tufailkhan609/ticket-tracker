"""Starter pytest suite for Class 5 Mini Ticket Tracker.

Uses pytest's built-in `tmp_path` fixture so every test runs against its own
brand-new temporary SQLite file and never touches your real `tickets.db`.
"""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

# Add the `08_class5_starter_repo/` folder to `sys.path` so `from app.main import create_app` works.
STARTER_ROOT = Path(__file__).resolve().parents[1]
if str(STARTER_ROOT) not in sys.path:
    sys.path.insert(0, str(STARTER_ROOT))

from app.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    """Create a TestClient backed by a fresh temporary SQLite file."""
    app = create_app(db_path=tmp_path / "test_tickets.db")
    return TestClient(app)


def test_health(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_create_and_list_ticket(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    create_resp = client.post(
        "/tickets",
        json={"title": "Finish Class 5 starter", "description": "Implement PATCH", "priority": "high"},
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["title"] == "Finish Class 5 starter"
    assert created["status"] == "open"

    list_resp = client.get("/tickets")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 1
    assert items[0]["id"] == created["id"]


def test_update_ticket_status(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Update me"}).json()

    resp = client.patch(f"/tickets/{created['id']}", json={"status": "done"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "done"


def test_create_ticket_invalid_priority(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post("/tickets", json={"title": "Bad priority", "priority": "critical"})
    assert resp.status_code == 422


def test_update_missing_ticket_returns_404(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.patch("/tickets/9999", json={"status": "done"})
    assert resp.status_code == 404


def test_update_ticket_priority_and_status_together(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Both fields"}).json()

    resp = client.patch(
        f"/tickets/{created['id']}", json={"status": "in_progress", "priority": "high"}
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "in_progress"
    assert resp.json()["priority"] == "high"


def test_update_persists_in_database(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Persist me"}).json()
    client.patch(f"/tickets/{created['id']}", json={"status": "done"})

    listed = client.get("/tickets").json()
    assert listed[0]["status"] == "done"


def test_update_invalid_status_returns_422(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Bad status"}).json()

    resp = client.patch(f"/tickets/{created['id']}", json={"status": "finished"})
    assert resp.status_code == 422


def test_update_empty_body_returns_422(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Nothing to change"}).json()

    resp = client.patch(f"/tickets/{created['id']}", json={})
    assert resp.status_code == 422


def test_create_ticket_empty_title_returns_422(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    assert client.post("/tickets", json={"title": ""}).status_code == 422
    assert client.post("/tickets", json={"title": "   "}).status_code == 422


def test_filter_tickets_by_status_and_priority(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    first = client.post("/tickets", json={"title": "A", "priority": "high"}).json()
    client.post("/tickets", json={"title": "B", "priority": "low"})
    client.patch(f"/tickets/{first['id']}", json={"status": "done"})

    assert len(client.get("/tickets", params={"priority": "low"}).json()) == 1
    done = client.get("/tickets", params={"status": "done"}).json()
    assert [t["title"] for t in done] == ["A"]
    assert client.get("/tickets", params={"status": "nope"}).status_code == 422


def test_delete_ticket(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Delete me"}).json()

    assert client.delete(f"/tickets/{created['id']}").status_code == 204
    assert client.get("/tickets").json() == []
    assert client.delete(f"/tickets/{created['id']}").status_code == 404
