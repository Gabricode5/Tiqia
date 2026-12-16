"""Fixtures des tests connecteur.

- `glpi_client` / `test_config` : purs (fixtures JSON, aucune base).
- `test_store` / `test_poller` : fixture `db` -> Postgres pour `processed_tickets`
  (pgvector inutile ici). CONNECTOR_TEST_DATABASE_URL doit contenir "test".
"""
import os
import tempfile

import pytest

# Fichier de configuration web isolé (jamais /app/config sur la machine de test).
os.environ.setdefault("TIQIA_CONFIG_PATH", os.path.join(tempfile.mkdtemp(prefix="tiqia-test-"), "tiqia.json"))

os.environ.setdefault("MISTRAL_API_KEY", "dummy-for-tests")
os.environ.setdefault("GLPI_URL", "https://glpi.test.local/apirest.php")
os.environ.setdefault("GLPI_APP_TOKEN", "app-token-test")
os.environ.setdefault("GLPI_USER_TOKEN", "user-token-test")

CONN_TEST_DB = os.environ.get(
    "CONNECTOR_TEST_DATABASE_URL", "postgresql://postgres@127.0.0.1:55432/connector_test"
)
if "test" not in CONN_TEST_DB.lower():
    raise RuntimeError(f"CONNECTOR_TEST_DATABASE_URL ne ressemble pas à une base de test : {CONN_TEST_DB!r}")
os.environ["CONNECTOR_DATABASE_URL"] = CONN_TEST_DB
# kb_sync écrit aussi dans knowledge_chunk (rag_core) : même base de test, comme dans le
# paquet deploy/ où les deux schémas partagent une seule base pgvector.
os.environ.setdefault("RAG_DATABASE_URL", CONN_TEST_DB)

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

import glpi_connector.models  # noqa: E402,F401  (enregistre ProcessedTicket sur Base)
from glpi_connector.db import Base  # noqa: E402

_engine = create_engine(CONN_TEST_DB)
_Session = sessionmaker(bind=_engine, autocommit=False, autoflush=False)


@pytest.fixture(scope="session")
def _schema():
    Base.metadata.create_all(_engine)
    yield
    Base.metadata.drop_all(_engine)


@pytest.fixture
def db(_schema):
    with _engine.connect() as conn:
        conn.execute(text("TRUNCATE TABLE processed_tickets, uncovered_topics, processed_jira_issues RESTART IDENTITY CASCADE"))
        conn.commit()
    session = _Session()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def new_db_session(_schema):
    """Ouvre une session DB fraîche (simulateur de redémarrage du worker : même base,
    nouvelle session/process)."""

    def _open():
        return _Session()

    return _open


@pytest.fixture(autouse=True)
def _isolated_runtime_config(tmp_path, monkeypatch):
    """Chaque test part d'un fichier de configuration vide (assistant / réglages web)."""
    from glpi_connector import runtime_config
    monkeypatch.setattr(runtime_config, "CONFIG_PATH", tmp_path / "tiqia.json")


# --- Licences de test : paire de clés éphémère, jamais la clé de production ------------
@pytest.fixture(scope="session")
def _test_signing_key():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    return Ed25519PrivateKey.generate()


@pytest.fixture(autouse=True)
def _test_public_key(_test_signing_key, monkeypatch):
    import base64

    from cryptography.hazmat.primitives import serialization

    from glpi_connector import licensing
    raw = _test_signing_key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    monkeypatch.setattr(licensing, "PUBLIC_KEY_B64", base64.b64encode(raw).decode())


@pytest.fixture
def issue_licence(_test_signing_key):
    """issue_licence(jours=30, formule="on-premise", **champs) -> texte du fichier licence."""
    from datetime import date, timedelta

    from glpi_connector import licensing
    from glpi_connector.licence_admin import build_payload

    def _issue(days: int = 30, formule: str = "on-premise", client: str = "Client Test", **extra):
        payload = build_payload(client=client, email="it@client.test", formule=formule,
                                expires_on=date.today() + timedelta(days=days), **extra)
        return licensing.sign_licence(payload, _test_signing_key)
    return _issue


@pytest.fixture
def licensed(issue_licence):
    """Enregistre une licence valide dans le fichier de configuration du test."""
    from glpi_connector import runtime_config
    runtime_config.update(licence=issue_licence())
