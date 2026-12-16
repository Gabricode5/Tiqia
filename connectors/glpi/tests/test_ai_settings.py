"""Réglages IA choisis après l'installation (glpi_connector.ai_settings)."""
import pytest
from sqlalchemy import text

from glpi_connector import ai_settings, runtime_config
from glpi_connector.ai_settings import AiSettings


def _clear_llm_env(monkeypatch):
    for var in ("MISTRAL_API_KEY", "GEMINI_API_KEY", "RAG_GENERATION_MODEL", "RAG_EMBEDDING_MODEL"):
        monkeypatch.delenv(var, raising=False)


def test_not_configured_without_env_nor_file(monkeypatch):
    _clear_llm_env(monkeypatch)
    s = ai_settings.load_ai_settings()
    assert not s.configured and s.source == "none"
    with pytest.raises(ai_settings.AiNotConfigured):
        ai_settings.build_ai(s)


def test_env_fallback_keeps_existing_installations_running(monkeypatch):
    _clear_llm_env(monkeypatch)
    monkeypatch.setenv("MISTRAL_API_KEY", "m-key")
    monkeypatch.setenv("RAG_GENERATION_MODEL", "mistral-large-latest")
    s = ai_settings.load_ai_settings()
    assert (s.mode, s.provider, s.source) == ("api", "mistral", "env")
    embedder, generator = ai_settings.build_ai(s)
    assert embedder.dimension == 1024 and generator.model == "mistral-large-latest"


def test_gemini_env_is_ignored(monkeypatch):
    """IA européenne : une clé Gemini dans le .env ne configure plus rien."""
    _clear_llm_env(monkeypatch)
    monkeypatch.setenv("GEMINI_API_KEY", "g-key")
    monkeypatch.setenv("RAG_GENERATION_MODEL", "gemini-3.5-flash-lite")
    monkeypatch.setenv("RAG_EMBEDDING_MODEL", "gemini-embedding-001")
    s = ai_settings.load_ai_settings()
    assert not s.configured and s.source == "none"


def test_saved_gemini_settings_are_refused(monkeypatch):
    """Réglage Gemini enregistré avant son retrait : la passerelle s'arrête de traiter et
    demande un autre choix, au lieu d'appeler Google."""
    _clear_llm_env(monkeypatch)
    ai_settings.save_ai_settings(AiSettings(
        mode="api", provider="gemini", api_key="g-key",
        generation_model="gemini-3.5-flash-lite", embedding_model="gemini-embedding-001",
    ))
    s = ai_settings.load_ai_settings()
    assert s.source == "page" and not s.configured
    with pytest.raises(ai_settings.AiNotConfigured, match="plus pris en charge"):
        ai_settings.build_ai(s)
    assert list(ai_settings.API_PROVIDERS) == ["mistral"]


def test_web_settings_override_env(monkeypatch):
    _clear_llm_env(monkeypatch)
    monkeypatch.setenv("MISTRAL_API_KEY", "m-key")
    ai_settings.save_ai_settings(AiSettings(
        mode="local", local_url="http://ia.local:11434/v1",
        generation_model="qwen2.5", embedding_model="bge-m3", embedding_dimension=1024,
    ))
    s = ai_settings.load_ai_settings()
    assert (s.mode, s.source) == ("local", "page")
    embedder, generator = ai_settings.build_ai(s)
    assert (embedder.model, embedder.dimension, generator.model) == ("bge-m3", 1024, "qwen2.5")
    assert runtime_config.load()["ai"]["local_url"] == "http://ia.local:11434/v1"


def test_local_mode_requires_measured_dimension():
    s = AiSettings(mode="local", local_url="http://ia:11434/v1", generation_model="g", embedding_model="e")
    assert not s.configured


def test_api_model_must_belong_to_provider():
    from rag_core.llm.errors import UnknownProviderError
    s = AiSettings(mode="api", provider="mistral", api_key="k",
                   generation_model="gemini-3.5-flash-lite", embedding_model="mistral-embed")
    with pytest.raises(UnknownProviderError):
        ai_settings.build_ai(s)


# --- Base vectorielle alignée sur le modèle d'embedding ------------------------------
@pytest.fixture
def dbs(_schema):
    import rag_core.models  # noqa: F401
    from rag_core.db import Base as RagBase
    from rag_core.db import SessionLocal as RagSession
    from rag_core.db import engine as rag_engine

    from tests.conftest import _Session

    with rag_engine.connect() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.commit()
    RagBase.metadata.create_all(rag_engine)
    with rag_engine.connect() as conn:
        conn.execute(text("TRUNCATE TABLE knowledge_chunk, ingested_sources, gateway_settings RESTART IDENTITY CASCADE"))
        conn.commit()
    with RagSession() as rag_db, _Session() as state_db:
        yield rag_db, state_db


def _add_chunk(rag_db, dim):
    from rag_core.models import KnowledgeChunk
    rag_db.add(KnowledgeChunk(contenu="x" * 100, embedding=[0.1] * dim, source="a.txt", category="faq"))
    rag_db.commit()


def _count(rag_db):
    return rag_db.execute(text("SELECT count(*) FROM knowledge_chunk")).scalar()


def test_existing_base_with_same_dimension_is_adopted(dbs):
    rag_db, state_db = dbs
    _add_chunk(rag_db, 1536)
    assert ai_settings.ensure_index_matches(rag_db, state_db, "gemini:gemini-embedding-001:1536", 1536) is False
    assert _count(rag_db) == 1
    assert ai_settings.current_signature(state_db) == "gemini:gemini-embedding-001:1536"


def test_existing_base_with_other_dimension_is_reset(dbs):
    rag_db, state_db = dbs
    _add_chunk(rag_db, 1536)
    assert ai_settings.ensure_index_matches(rag_db, state_db, "mistral:mistral-embed:1024", 1024) is True
    assert _count(rag_db) == 0
    _add_chunk(rag_db, 1024)   # la colonne accepte la nouvelle dimension
    assert _count(rag_db) == 1


def test_model_change_resets_base_and_registry(dbs):
    rag_db, state_db = dbs
    from glpi_connector.models import IngestedSource
    ai_settings.ensure_index_matches(rag_db, state_db, "local:bge-m3:1024", 1024)
    _add_chunk(rag_db, 1024)
    state_db.add(IngestedSource(source="a.txt", sha256="0" * 64, category="faq", chunks=1))
    state_db.commit()

    assert ai_settings.ensure_index_matches(rag_db, state_db, "mistral:mistral-embed:1024", 1024) is True
    assert _count(rag_db) == 0
    assert state_db.query(IngestedSource).count() == 0   # tout sera réindexé
    assert ai_settings.index_ready(state_db, "mistral:mistral-embed:1024")


def test_same_signature_with_foreign_vectors_is_reset(dbs):
    """Signature à jour mais vecteurs d'un autre modèle (ex. ancien script d'ingestion) :
    la base est vidée, jamais mélangée."""
    rag_db, state_db = dbs
    ai_settings.ensure_index_matches(rag_db, state_db, "mistral:mistral-embed:1024", 1024)
    _add_chunk(rag_db, 1024)
    _add_chunk(rag_db, 1536)
    assert ai_settings.vector_dimensions(rag_db) == {1024: 1, 1536: 1}
    assert ai_settings.ensure_index_matches(rag_db, state_db, "mistral:mistral-embed:1024", 1024) is True
    assert ai_settings.vector_dimensions(rag_db) == {}


def test_mistral_settings_never_build_gemini(monkeypatch):
    """« Mistral UE » : avec Mistral choisi, ni l'embedding ni la rédaction ne passent par Gemini,
    même si une clé Gemini traîne dans l'environnement."""
    from rag_core.llm.gemini import GeminiProvider
    from rag_core.llm.mistral import MistralProvider

    _clear_llm_env(monkeypatch)
    monkeypatch.setenv("MISTRAL_API_KEY", "m-key")
    monkeypatch.setenv("GEMINI_API_KEY", "g-key")
    monkeypatch.setattr(GeminiProvider, "__init__", lambda *_a, **_k: pytest.fail("Gemini instancié"))
    s = ai_settings.load_ai_settings()
    assert (s.provider, s.generation_model, s.embedding_model) == ("mistral", "mistral-small-latest", "mistral-embed")
    embedder, generator = ai_settings.build_ai(s)
    assert isinstance(embedder.provider, MistralProvider) and isinstance(generator.provider, MistralProvider)
    assert embedder.dimension == 1024


def test_knowledge_base_empty_probe(dbs):
    from glpi_connector import poller

    rag_db, _state_db = dbs
    assert poller._knowledge_base_empty() is True
    _add_chunk(rag_db, 1024)
    assert poller._knowledge_base_empty() is False
