"""Idempotence du poller Jira : registre des demandes déjà traitées (clé Jira).

Mêmes règles que glpi_connector.store : une demande en « error » est retentée, une
demande seulement simulée (mode à blanc) redevient éligible en mode réel.
"""
from sqlalchemy.orm import Session

from glpi_connector.models import ProcessedJiraIssue


def is_processed(db: Session, issue_key: str, *, retry_dry_run: bool = False) -> bool:
    status = (
        db.query(ProcessedJiraIssue.status)
        .filter(ProcessedJiraIssue.issue_key == issue_key)
        .scalar()
    )
    if status is None or status == "error":
        return False
    return not (retry_dry_run and status == "dry_run")


def record(
    db: Session,
    issue_key: str,
    *,
    status: str,
    comment_id: str | None = None,
    suggestion_chars: int | None = None,
    detail: str | None = None,
) -> ProcessedJiraIssue:
    row = db.get(ProcessedJiraIssue, issue_key)
    if row is None:
        row = ProcessedJiraIssue(issue_key=issue_key)
        db.add(row)
    row.status = status
    row.comment_id = comment_id
    row.suggestion_chars = suggestion_chars
    row.detail = detail
    db.commit()
    return row
