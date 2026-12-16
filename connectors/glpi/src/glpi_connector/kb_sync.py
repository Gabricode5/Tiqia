"""Synchronisation idempotente d'un dossier de documents vers la base de connaissances.

Le dossier est la SOURCE DE VÉRITÉ : à chaque passage,
  - un fichier nouveau est indexé ;
  - un fichier modifié (empreinte SHA-256 différente) est réindexé (anciens chunks retirés) ;
  - un fichier inchangé est ignoré (aucun appel d'embedding, donc aucun coût) ;
  - un fichier retiré du dossier voit ses chunks retirés (`prune`, limité à la catégorie
    synchronisée pour ne jamais toucher une source ingérée par un autre moyen).

Conçu pour tourner à CHAQUE démarrage (service `gateway-ingest` du paquet deploy/) : un
redémarrage sans changement ne coûte rien et ne duplique rien.
"""
from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

SUPPORTED_SUFFIXES = (".txt", ".pdf", ".docx")


@dataclass
class SyncReport:
    added: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    failed: dict[str, str] = field(default_factory=dict)
    chunks_inserted: int = 0

    def summary(self) -> str:
        return (
            f"{len(self.added)} ajouté(s), {len(self.updated)} mis à jour, "
            f"{len(self.unchanged)} inchangé(s), {len(self.removed)} retiré(s), "
            f"{len(self.failed)} en échec, {self.chunks_inserted} passage(s) indexé(s)"
        )


def list_documents(directory: Path) -> list[Path]:
    return sorted(
        p for p in directory.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_SUFFIXES and not p.name.startswith(".")
    )


def _delete_chunks(rag_db: Session, source: str) -> int:
    from rag_core.models import KnowledgeChunk

    return rag_db.query(KnowledgeChunk).filter(KnowledgeChunk.source == source).delete()


def sync_directory(
    rag_db: Session,
    state_db: Session,
    directory: Path,
    *,
    category: str | None = None,
    prune: bool = True,
    embedder=None,
) -> SyncReport:
    """Synchronise `directory` vers knowledge_chunk. `embedder` injectable pour les tests."""
    from rag_core.ingest import ingest_file

    from glpi_connector.models import IngestedSource

    report = SyncReport()
    documents = list_documents(directory)
    seen: set[str] = set()

    for path in documents:
        source = path.name
        seen.add(source)
        content = path.read_bytes()
        digest = hashlib.sha256(content).hexdigest()
        known = state_db.get(IngestedSource, source)
        if known is not None and known.sha256 == digest:
            report.unchanged.append(source)
            continue

        try:
            # Retire les anciens chunks de cette source (fichier modifié, ou ingéré avant
            # l'existence de ce registre), puis réindexe. ingest_file ne commit qu'à la fin :
            # en cas d'échec, le rollback restaure aussi les chunks supprimés.
            _delete_chunks(rag_db, source)
            result = ingest_file(rag_db, content, source, category=category, embedder=embedder)
        except Exception as exc:  # noqa: BLE001 -- un document illisible ne bloque pas les autres
            rag_db.rollback()
            report.failed[source] = str(exc)
            logger.error("%s : échec de l'indexation -- %s", source, exc)
            continue

        if known is None:
            state_db.add(IngestedSource(source=source, sha256=digest, category=category, chunks=result.inserted))
            report.added.append(source)
        else:
            known.sha256 = digest
            known.category = category
            known.chunks = result.inserted
            report.updated.append(source)
        state_db.commit()
        report.chunks_inserted += result.inserted
        logger.info("%s : %d chunks indexés", source, result.inserted)

    if prune:
        if not documents:
            # Garde-fou : un dossier vide (volume non monté, mauvais chemin) ne doit jamais
            # vider la base de connaissances.
            logger.warning("Aucun document dans %s : retrait des sources ignoré par sécurité.", directory)
        else:
            stale = (
                state_db.query(IngestedSource)
                .filter(IngestedSource.category.is_(None) if category is None else IngestedSource.category == category)
                .all()
            )
            for row in stale:
                if row.source in seen:
                    continue
                _delete_chunks(rag_db, row.source)
                rag_db.commit()
                state_db.delete(row)
                state_db.commit()
                report.removed.append(row.source)
                logger.info("%s : retiré de la base (fichier supprimé du dossier)", row.source)

    return report


# Verrou Postgres : la synchronisation peut être lancée au démarrage (gateway-ingest) ET
# depuis la page de réglages ; jamais deux à la fois.
_SYNC_LOCK_ID = 74_211_001


def run_full_sync(directory: Path, *, category: str | None = None, prune: bool = True) -> SyncReport | None:
    """Synchronisation complète avec les réglages IA courants. Utilisée par le service
    gateway-ingest et par le bouton « Resynchroniser » de la page de réglages.

    Retourne None si rien n'a été fait (IA non configurée, synchronisation déjà en cours).
    """
    from rag_core.db import SessionLocal as RagSession
    from sqlalchemy import text

    from glpi_connector import ai_settings
    from glpi_connector.db import SessionLocal as StateSession

    with RagSession() as rag_db, StateSession() as state_db:
        settings = ai_settings.load_ai_settings(state_db)
        try:
            embedder, _generator = ai_settings.build_ai(settings)
        except ai_settings.AiNotConfigured as exc:
            logger.warning("%s La documentation sera indexée une fois l'IA choisie.", exc)
            ai_settings.set_kb_status(state_db, "idle", "En attente du choix de l'IA (page /reglages).")
            return None

        if not rag_db.execute(text("SELECT pg_try_advisory_lock(:id)"), {"id": _SYNC_LOCK_ID}).scalar():
            logger.info("Synchronisation déjà en cours ailleurs : rien à faire.")
            return None
        try:
            ai_settings.set_kb_status(state_db, "running", "Indexation de la documentation en cours…")
            signature = ai_settings.embedding_signature(settings, embedder.dimension)
            if ai_settings.ensure_index_matches(rag_db, state_db, signature, embedder.dimension):
                logger.info("Réindexation complète avec %s.", settings.label())
            report = sync_directory(rag_db, state_db, directory, category=category, prune=prune, embedder=embedder)
            message = f"Base à jour : {report.summary()}."
            if report.failed:
                message += " Documents en échec : " + ", ".join(report.failed)
            ai_settings.set_kb_status(state_db, "idle", message, report={
                "added": report.added, "updated": report.updated, "removed": report.removed,
                "unchanged": len(report.unchanged), "failed": report.failed,
            })
            return report
        except Exception as exc:
            rag_db.rollback()
            ai_settings.set_kb_status(state_db, "error", f"Échec de l'indexation : {exc}")
            raise
        finally:
            rag_db.execute(text("SELECT pg_advisory_unlock(:id)"), {"id": _SYNC_LOCK_ID})
            rag_db.commit()
