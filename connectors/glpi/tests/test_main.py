"""API du connecteur : /health et /admin/status."""
import pytest
from fastapi.testclient import TestClient

from glpi_connector import config
from glpi_connector.main import app


def test_health_reports_dry_run_and_defaults():
    client = TestClient(app)
    body = client.get("/health").json()
    assert body["status"] == "ok"
    assert body["dry_run"] is True
    assert body["response_mode"] == "suggested"
    assert body["followup_itemtype"] == "ITILFollowup"
    assert body["followup_is_private"] is True


ADMIN_KEY = "test-admin-key"


@pytest.fixture
def admin_key(monkeypatch):
    monkeypatch.setattr(config, "GATEWAY_ADMIN_KEY", ADMIN_KEY)


def test_admin_status_returns_counts(db, admin_key):
    from glpi_connector import store
    from glpi_connector.db import get_session

    store.record(db, 1, status="dry_run")
    store.record(db, 2, status="dry_run")

    def _override_session():
        yield db

    app.dependency_overrides[get_session] = _override_session
    try:
        body = TestClient(app).get("/admin/status", headers={"X-Admin-Key": ADMIN_KEY}).json()
    finally:
        app.dependency_overrides.clear()
    assert body["dry_run"] is True
    assert body["processed"] == {"dry_run": 2}


# Audit sécurité 2026-12-05 : /admin/* était ouvert à tout le réseau du client.
@pytest.mark.parametrize("method,path", [("get", "/admin/status"), ("post", "/admin/poll")])
@pytest.mark.parametrize("headers", [{}, {"X-Admin-Key": "wrong"}])
def test_admin_routes_reject_missing_or_wrong_key(admin_key, method, path, headers):
    resp = getattr(TestClient(app), method)(path, headers=headers)
    assert resp.status_code == 403


@pytest.mark.parametrize("method,path", [("get", "/admin/status"), ("post", "/admin/poll")])
def test_admin_routes_closed_when_no_key_configured(monkeypatch, method, path):
    monkeypatch.setattr(config, "GATEWAY_ADMIN_KEY", "")
    resp = getattr(TestClient(app), method)(path, headers={"X-Admin-Key": ""})
    assert resp.status_code == 403


def test_health_stays_public():
    assert TestClient(app).get("/health").status_code == 200
