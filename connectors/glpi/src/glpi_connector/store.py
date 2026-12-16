"""Idempotence du poller : registre des tickets GLPI déjà traités.

`is_processed` est la garde appelée AVANT tout traitement d'un ticket ; `record` inscrit
le résultat. L'état vit en base -> un redémarrage du worker ne provoque aucun retraitement.
"""
from sqlalchemy.orm import Session

from glpi_connector.models import ProcessedTicket, UncoveredTopic


def is_processed(db: Session, glpi_ticket_id: int, *, retry_dry_run: bool = False) -> bool:
    """Un ticket en « error » (IA momentanément indisponible, quota dépassé...) est retenté
    au passage suivant : rien n'a été écrit dans GLPI.
    retry_dry_run : en mode réel, un ticket seulement simulé (mode à blanc) n'a encore
    rien reçu dans GLPI -> il redevient éligible, sinon il resterait sans suggestion."""
    status = (
        db.query(ProcessedTicket.status)
        .filter(ProcessedTicket.glpi_ticket_id == glpi_ticket_id)
        .scalar()
    )
    if status is None or status == "error":
        return False
    return not (retry_dry_run and status == "dry_run")


def record(
    db: Session,
    glpi_ticket_id: int,
    *,
    status: str,
    followup_id: int | None = None,
    suggestion_chars: int | None = None,
    detail: str | None = None,
) -> ProcessedTicket:
    """Inscrit (ou met à jour) le résultat de traitement d'un ticket. Idempotent :
    ré-appeler pour un ticket déjà présent met simplement à jour la ligne."""
    row = db.get(ProcessedTicket, glpi_ticket_id)
    if row is None:
        row = ProcessedTicket(glpi_ticket_id=glpi_ticket_id)
        db.add(row)
    row.status = status
    row.followup_id = followup_id
    row.suggestion_chars = suggestion_chars
    row.detail = detail
    db.commit()
    return row


def record_uncovered(
    db: Session, glpi_ticket_id: int, *, title: str, category: str = "", similarity: float | None = None
) -> UncoveredTopic:
    """Enregistre (ou met à jour) un sujet non couvert par la documentation."""
    row = db.get(UncoveredTopic, glpi_ticket_id)
    if row is None:
        row = UncoveredTopic(glpi_ticket_id=glpi_ticket_id)
        db.add(row)
    row.title = (title or "").strip()[:255] or f"Ticket {glpi_ticket_id}"
    row.category = (category or "").strip()[:255]
    row.similarity = similarity
    db.commit()
    return row


def uncovered_summary(db: Session, limit: int = 50) -> list[dict]:
    """Sujets non couverts regroupés par (titre, catégorie), du plus fréquent au moins
    fréquent : les procédures à écrire en priorité."""
    from sqlalchemy import func

    key = func.lower(func.trim(UncoveredTopic.title))
    rows = (
        db.query(
            func.min(UncoveredTopic.title),
            UncoveredTopic.category,
            func.count(UncoveredTopic.glpi_ticket_id),
            func.max(UncoveredTopic.created_at),
        )
        .group_by(key, UncoveredTopic.category)
        .order_by(func.count(UncoveredTopic.glpi_ticket_id).desc(), func.min(UncoveredTopic.title))
        .limit(limit)
        .all()
    )
    return [
        {"title": t, "category": c, "count": n, "last_seen": last}
        for t, c, n, last in rows
    ]


def counts_by_status(db: Session) -> dict[str, int]:
    from sqlalchemy import func

    rows = (
        db.query(ProcessedTicket.status, func.count(ProcessedTicket.glpi_ticket_id))
        .group_by(ProcessedTicket.status)
        .all()
    )
    return {status: n for status, n in rows}
