"""Boucle de traitement Jira : demandes JSM -> suggestion rag_core -> commentaire interne.

Pendant exact de glpi_connector.poller pour Jira Service Management. Le cœur de réponse
(documentation, Mistral, seuil de couverture, zone grise) et la composition du texte
(préfixe « [Suggestion IA - à valider] », mention AI Act) sont ceux du flux GLPI,
réutilisés tels quels : aucun comportement GLPI n'est modifié.

`run_once` fait UN passage. En mode à blanc (défaut, strict), il LOGUE ce qu'il
déposerait et n'émet AUCUN appel d'écriture Jira.
"""
import logging
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from glpi_connector import jira_store, runtime_config
from glpi_connector.jira_client import JiraClient
from glpi_connector.poller import _answer_fn_from_settings, _compose_followup

logger = logging.getLogger(__name__)


@dataclass
class JiraPollStats:
    seen: int = 0
    already_processed: int = 0
    answered: int = 0
    dry_run: int = 0
    skipped_empty: int = 0
    out_of_scope: int = 0
    errors: int = 0
    would_post: list[dict] = field(default_factory=list)


def question_text(issue: dict) -> str:
    """Résumé + description : sur un portail Jira, l'essentiel tient souvent dans le
    résumé et la description le précise (ou reste vide)."""
    summary = (issue.get("summary") or "").strip()
    description = (issue.get("description") or "").strip()
    if not description:
        return summary
    if not summary or description.lower().startswith(summary.lower()):
        return description
    return f"{summary}\n{description}"


def run_once(
    db: Session,
    client: JiraClient,
    *,
    jql: str,
    limit: int = 50,
    dry_run: bool | None = None,
    answer_fn=None,
) -> JiraPollStats:
    dry_run = runtime_config.dry_run() if dry_run is None else dry_run
    stats = JiraPollStats()
    if answer_fn is None:
        answer_fn = _answer_fn_from_settings(db)
        if answer_fn is None:
            return stats

    for issue in client.search_issues(jql, limit=limit):
        stats.seen += 1
        key = issue["key"]

        if jira_store.is_processed(db, key, retry_dry_run=not dry_run):
            stats.already_processed += 1
            continue

        question = question_text(issue)
        if not question:
            jira_store.record(db, key, status="skipped_empty")
            stats.skipped_empty += 1
            continue

        try:
            result = answer_fn(question)
            if getattr(result, "out_of_scope", False):
                # Documentation muette : on se tait, rien n'est écrit dans Jira.
                similarity = getattr(result, "best_match_similarity", None)
                detail = None if similarity is None else f"similarité {similarity:.3f}"
                if getattr(result, "relevance_judged", None) is False:
                    detail = f"{detail}, procédure jugée hors sujet par l'IA"
                jira_store.record(db, key, status="out_of_scope", detail=detail)
                stats.out_of_scope += 1
                logger.info("Demande %s hors périmètre de la documentation : aucune suggestion.", key)
                continue
            body = _compose_followup(result.suggestion)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Demande %s : échec génération de la suggestion", key)
            jira_store.record(db, key, status="error", detail=str(exc))
            stats.errors += 1
            continue

        if dry_run:
            preview = {"issue_key": key, "public": False, "content": body}
            logger.info(
                "[DRY_RUN] demande %s -> commentaire interne, %d caractères, AUCUN appel Jira.\n%s",
                key, len(body), body,
            )
            stats.would_post.append(preview)
            jira_store.record(db, key, status="dry_run", suggestion_chars=len(result.suggestion))
            stats.dry_run += 1
            continue

        try:
            created = client.add_internal_comment(key, body)
        except Exception as exc:  # noqa: BLE001 -- une demande refusée ne bloque pas les autres
            logger.exception("Demande %s : dépôt du commentaire interne refusé par Jira", key)
            jira_store.record(db, key, status="error", detail=str(exc))
            stats.errors += 1
            continue
        jira_store.record(
            db, key, status="answered",
            comment_id=str(created.get("id")) if created.get("id") is not None else None,
            suggestion_chars=len(result.suggestion),
        )
        stats.answered += 1

    logger.info(
        "Passage Jira terminé : vus=%d déjà=%d répondus=%d dry_run=%d hors_périmètre=%d vides=%d erreurs=%d",
        stats.seen, stats.already_processed, stats.answered, stats.dry_run, stats.out_of_scope,
        stats.skipped_empty, stats.errors,
    )
    return stats
