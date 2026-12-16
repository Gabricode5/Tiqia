"""Correctifs de l'audit sécurité du 2026-12-05 (/cso) :

1. L'IP de rate limiting ne doit plus venir de la valeur la plus à gauche de
   X-Forwarded-For (falsifiable par le client, Render ne fait qu'ajouter à droite).
2. La facture Mistral doit être bornée : taille max de la question + plafond global.

Les limites par IP sont testées sur POST /v1/sessions/guest, dont la limite est relue à
chaque requête (decorator callable) — même technique que test_guest_session_rate_limit.py.
"""
import pytest

import dependencies
from dependencies import limiter

SECRET = "test-internal-proxy-secret"


@pytest.fixture(autouse=True)
def _fresh_limiter():
    limiter.reset()
    yield
    limiter.reset()


@pytest.fixture
def guest_limit_2(monkeypatch):
    import routers.sessions as sessions_module
    monkeypatch.setattr(sessions_module, "GUEST_SESSION_RATE_LIMIT", "2/hour")


@pytest.fixture
def proxy_secret(monkeypatch):
    monkeypatch.setattr(dependencies, "INTERNAL_PROXY_SECRET", SECRET)


def _guest(client, headers):
    return client.post("/v1/sessions/guest", headers=headers).status_code


class TestForwardedForSpoofing:
    def test_spoofed_leftmost_ip_no_longer_bypasses_the_limit(self, client, guest_limit_2, proxy_secret):
        # Même vraie IP (à droite, posée par Render), fausse IP différente à gauche à chaque
        # requête : avant le correctif, chaque requête avait son propre compteur.
        assert _guest(client, {"X-Forwarded-For": "6.6.6.1, 198.51.100.10"}) == 200
        assert _guest(client, {"X-Forwarded-For": "6.6.6.2, 198.51.100.10"}) == 200
        assert _guest(client, {"X-Forwarded-For": "6.6.6.3, 198.51.100.10"}) == 429

    def test_relayed_client_ip_with_valid_secret_is_used(self, client, guest_limit_2, proxy_secret):
        # Trafic via le frontend : à droite, toujours l'IP du serveur frontend ; l'IP du
        # navigateur arrive dans l'en-tête relayé. Deux navigateurs = deux compteurs.
        frontend = {"X-Forwarded-For": "10.0.0.5", "X-Tiqia-Proxy-Secret": SECRET}
        assert _guest(client, {**frontend, "X-Tiqia-Client-IP": "198.51.100.20"}) == 200
        assert _guest(client, {**frontend, "X-Tiqia-Client-IP": "198.51.100.20"}) == 200
        assert _guest(client, {**frontend, "X-Tiqia-Client-IP": "198.51.100.20"}) == 429
        assert _guest(client, {**frontend, "X-Tiqia-Client-IP": "198.51.100.21"}) == 200

    def test_relayed_client_ip_with_wrong_secret_is_ignored(self, client, guest_limit_2, proxy_secret):
        # Un attaquant qui appelle le backend en direct et forge l'en-tête relayé sans le
        # secret retombe sur sa vraie IP (à droite).
        forged = {"X-Forwarded-For": "198.51.100.30", "X-Tiqia-Proxy-Secret": "guess"}
        assert _guest(client, {**forged, "X-Tiqia-Client-IP": "6.6.6.1"}) == 200
        assert _guest(client, {**forged, "X-Tiqia-Client-IP": "6.6.6.2"}) == 200
        assert _guest(client, {**forged, "X-Tiqia-Client-IP": "6.6.6.3"}) == 429


class TestGetClientIp:
    class _Req:
        def __init__(self, headers, host="127.0.0.1"):
            self.headers = {k.lower(): v for k, v in headers.items()}
            self.client = type("C", (), {"host": host})()
            self.scope = {"client": (host, 0)}

    def test_legacy_mode_without_secret_keeps_previous_behaviour(self, monkeypatch):
        monkeypatch.setattr(dependencies, "INTERNAL_PROXY_SECRET", "")
        req = self._Req({"X-Forwarded-For": "6.6.6.6, 198.51.100.10"}, host="6.6.6.6")
        assert dependencies.get_client_ip(req) == "6.6.6.6"

    def test_trusted_proxy_hops(self, monkeypatch):
        monkeypatch.setattr(dependencies, "INTERNAL_PROXY_SECRET", SECRET)
        monkeypatch.setattr(dependencies, "TRUSTED_PROXY_HOPS", 2)
        req = self._Req({"X-Forwarded-For": "6.6.6.6, 198.51.100.10, 10.0.0.1"})
        assert dependencies.get_client_ip(req) == "198.51.100.10"

    def test_no_forwarded_header_falls_back_to_socket_address(self, monkeypatch):
        monkeypatch.setattr(dependencies, "INTERNAL_PROXY_SECRET", SECRET)
        assert dependencies.get_client_ip(self._Req({}, host="192.0.2.9")) == "192.0.2.9"


def _new_session(client):
    resp = client.post("/v1/sessions/guest")
    assert resp.status_code == 200, resp.text
    return resp.json()["session"]["id"], resp.json()["access_token"]


class TestMistralCostBounds:
    def test_question_longer_than_4000_chars_is_rejected(self, client):
        session_id, token = _new_session(client)
        resp = client.post(
            "/v1/ask/stream",
            json={"question": "a" * 4001, "session_id": session_id, "mode": "rag_only"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 422

    def test_question_of_4000_chars_is_accepted(self, client):
        session_id, token = _new_session(client)
        resp = client.post(
            "/v1/ask/stream",
            json={"question": "a" * 4000, "session_id": session_id, "mode": "rag_only"},
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200

    def test_global_cap_applies_across_different_accounts(self, client, monkeypatch):
        import routers.ai as ai_module
        monkeypatch.setattr(ai_module, "GLOBAL_ASK_RATE_LIMIT", "2/hour")
        statuses = []
        for _ in range(3):  # 3 comptes invités distincts = 3 quotas individuels
            session_id, token = _new_session(client)
            statuses.append(client.post(
                "/v1/ask/stream",
                json={"question": "bonjour", "session_id": session_id, "mode": "rag_only"},
                headers={"Authorization": f"Bearer {token}"},
            ).status_code)
        assert statuses == [200, 200, 429]
