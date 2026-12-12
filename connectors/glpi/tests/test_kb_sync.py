"""Synchronisation idempotente du dossier de documentation (glpi_connector.kb_sync).

Aucun appel réseau : embedder factice qui compte ses appels.
"""
import pytest
from sqlalchemy import text

from glpi_connector.kb_sync import sync_directory

DOC_A = (
    "Pour réinitialiser votre mot de passe, rendez-vous sur le portail libre-service, "
    "cliquez sur Mot de passe oublié puis suivez les instructions reçues par courriel."
)
DOC_B = (
    "Si l'imprimante du deuxième étage ne répond plus, vérifiez qu'elle est allumée, "
    "puis redémarrez le spouleur d'impression depuis le gestionnaire des services Windows."
)


class CountingEmbedder:
    model = "fake"

    def __init__(self):
        from rag_core.config import EMBEDDING_DIMENSION
        self.dim = EMBEDDING_DIMENSION
        self.texts: list[str] = []

    def embed(self, texts):
        self.texts.extend(texts)
        return [[1.0] + [0.0] * (self.dim - 1) for _ in texts]


@pytest.fixture
def dbs(_schema):
    import rag_core.models  # noqa: F401
    from rag_core.db import Base as RagBase
    from rag_core.db import SessionLocal as RagSession
    from rag_core.db import engine as rag_engine

    with rag_engine.connect() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.commit()
    RagBase.metadata.create_all(rag_engine)
    with rag_engine.connect() as conn:
        conn.execute(text("TRUNCATE TABLE knowledge_chunk, ingested_sources RESTART IDENTITY CASCADE"))
        conn.commit()
    from tests.conftest import _Session
    with RagSession() as rag_db, _Session() as state_db:
        yield rag_db, state_db


def _chunks(rag_db, source=None):
    from rag_core.models import KnowledgeChunk
    q = rag_db.query(KnowledgeChunk)
    if source:
        q = q.filter(KnowledgeChunk.source == source)
    return q.count()


def test_second_run_without_changes_embeds_nothing_and_duplicates_nothing(dbs, tmp_path):
    rag_db, state_db = dbs
    (tmp_path / "a.txt").write_text(DOC_A, encoding="utf-8")
    (tmp_path / "b.txt").write_text(DOC_B, encoding="utf-8")

    first = CountingEmbedder()
    r1 = sync_directory(rag_db, state_db, tmp_path, category="faq", embedder=first)
    assert sorted(r1.added) == ["a.txt", "b.txt"]
    total = _chunks(rag_db)
    assert total >= 2

    second = CountingEmbedder()
    r2 = sync_directory(rag_db, state_db, tmp_path, category="faq", embedder=second)
    assert sorted(r2.unchanged) == ["a.txt", "b.txt"]
    assert second.texts == []           # aucun appel d'embedding = aucun coût
    assert _chunks(rag_db) == total     # aucun doublon


def test_modified_file_is_reindexed_without_duplicates(dbs, tmp_path):
    rag_db, state_db = dbs
    doc = tmp_path / "a.txt"
    doc.write_text(DOC_A, encoding="utf-8")
    sync_directory(rag_db, state_db, tmp_path, category="faq", embedder=CountingEmbedder())
    before = _chunks(rag_db, "a.txt")

    doc.write_text(DOC_A + " Le lien est valable une heure.", encoding="utf-8")
    report = sync_directory(rag_db, state_db, tmp_path, category="faq", embedder=CountingEmbedder())
    assert report.updated == ["a.txt"]
    assert _chunks(rag_db, "a.txt") == before


def test_removed_file_is_pruned(dbs, tmp_path):
    rag_db, state_db = dbs
    (tmp_path / "a.txt").write_text(DOC_A, encoding="utf-8")
    (tmp_path / "b.txt").write_text(DOC_B, encoding="utf-8")
    sync_directory(rag_db, state_db, tmp_path, category="faq", embedder=CountingEmbedder())

    (tmp_path / "b.txt").unlink()
    report = sync_directory(rag_db, state_db, tmp_path, category="faq", embedder=CountingEmbedder())
    assert report.removed == ["b.txt"]
    assert _chunks(rag_db, "b.txt") == 0
    assert _chunks(rag_db, "a.txt") > 0


def test_empty_directory_never_wipes_the_base(dbs, tmp_path):
    rag_db, state_db = dbs
    (tmp_path / "a.txt").write_text(DOC_A, encoding="utf-8")
    sync_directory(rag_db, state_db, tmp_path, category="faq", embedder=CountingEmbedder())

    (tmp_path / "a.txt").unlink()   # ex. volume non monté
    report = sync_directory(rag_db, state_db, tmp_path, category="faq", embedder=CountingEmbedder())
    assert report.removed == []
    assert _chunks(rag_db, "a.txt") > 0


def test_chunks_ingested_before_the_registry_are_replaced_not_duplicated(dbs, tmp_path):
    # Installations existantes : la FAQ a déjà été ingérée par l'ancien script, sans registre.
    rag_db, state_db = dbs
    from rag_core.ingest import ingest_file
    ingest_file(rag_db, DOC_A.encode(), "a.txt", category="faq", embedder=CountingEmbedder())
    legacy = _chunks(rag_db, "a.txt")

    (tmp_path / "a.txt").write_text(DOC_A, encoding="utf-8")
    sync_directory(rag_db, state_db, tmp_path, category="faq", embedder=CountingEmbedder())
    assert _chunks(rag_db, "a.txt") == legacy


def test_unreadable_file_fails_alone_and_keeps_its_old_chunks(dbs, tmp_path):
    rag_db, state_db = dbs
    (tmp_path / "a.txt").write_text(DOC_A, encoding="utf-8")
    (tmp_path / "b.txt").write_text(DOC_B, encoding="utf-8")
    sync_directory(rag_db, state_db, tmp_path, category="faq", embedder=CountingEmbedder())
    before_a = _chunks(rag_db, "a.txt")

    class BrokenEmbedder(CountingEmbedder):
        def embed(self, texts):
            raise RuntimeError("API d'embedding injoignable")

    (tmp_path / "a.txt").write_text(DOC_A + " Nouvelle version.", encoding="utf-8")
    report = sync_directory(rag_db, state_db, tmp_path, category="faq", embedder=BrokenEmbedder())
    assert "a.txt" in report.failed
    assert _chunks(rag_db, "a.txt") == before_a   # rollback : anciens chunks conservés
