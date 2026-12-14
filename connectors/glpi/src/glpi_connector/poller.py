"""Boucle de traitement : tickets GLPI -> suggestion rag_core -> suivi ITILFollowup.

`run_once` fait UN passage. En DRY_RUN (défaut, strict) il LOGUE ce qu'il posterait et
n'émet AUCUN appel d'écriture GLPI. `answer_fn` et le client sont injectables pour les
tests (aucune instance GLPI ni base vectorielle requise).
"""
import logging
import re
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from glpi_connector import config, runtime_config, store
from glpi_connector.glpi_client import GlpiClient

logger = logging.getLogger(__name__)

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


@dataclass
class PollStats:
    seen: int = 0
    already_processed: int = 0
    answered: int = 0
    dry_run: int = 0
    skipped_empty: int = 0
    out_of_scope: int = 0
    errors: int = 0
    would_post: list[dict] = field(default_factory=list)  # aperçu des suivis en dry-run


def _plain_text(ticket: dict) -> str:
    raw = ticket.get("content") or ""
    text = _WS_RE.sub(" ", _TAG_RE.sub(" ", raw)).strip()
    return text or (ticket.get("name") or "").strip()


def _compose_followup(suggestion: str) -> str:
    parts = [config.SUGGESTION_PREFIX, "", suggestion.strip()]
    if config.AI_DISCLOSURE:
        parts += ["", config.AI_DISCLOSURE]
    return "\n".join(parts).strip()


def _category(client: GlpiClient, ticket: dict, cache: dict[int, str]) -> str:
    """Catégorie du ticket, pour la liste des sujets non couverts. Jamais bloquant."""
    cid = ticket.get("itilcategories_id")
    if isinstance(cid, str):          # déjà résolue (expand_dropdowns)
        return cid if cid != "0" else ""
    if not cid:
        return ""
    if cid not in cache:
        try:
            cache[cid] = client.get_category_name(cid)
        except Exception:  # noqa: BLE001 -- l'absence de catégorie ne doit rien empêcher
            logger.warning("Catégorie %s illisible dans GLPI.", cid)
            cache[cid] = ""
    return cache[cid]


def _knowledge_base_empty() -> bool:
    from rag_core.db import SessionLocal as RagSession
    from sqlalchemy import text

    with RagSession() as rag_db:
        return not rag_db.execute(text("SELECT EXISTS (SELECT 1 FROM knowledge_chunk)")).scalar()


def _answer_fn_from_settings(db: Session):
    """answer_fn de production, construite à partir des réglages IA courants (page
    /reglages, sinon .env). Retourne None si l'IA n'est pas prête : le passage est alors
    sauté SANS marquer les tickets comme traités (ils seront repris au passage suivant).
    Import différé : le connecteur reste importable sans base vectorielle."""
    from rag_core.db import SessionLocal as RagSession
    from rag_core.pipeline import answer as rag_answer

    from glpi_connector import ai_settings

    settings = ai_settings.load_ai_settings(db)
    try:
        embedder, generator = ai_settings.build_ai(settings)
    except ai_settings.AiNotConfigured as exc:
        logger.warning("%s Aucun ticket traité.", exc)
        return None
    if not ai_settings.index_ready(db, ai_settings.embedding_signature(settings, embedder.dimension)):
        logger.info("Base de connaissances en cours d'indexation : tickets mis en attente.")
        return None
    if _knowledge_base_empty():
        # Réindexation ratée (IA injoignable, crédit épuisé...) ou documentation pas encore
        # déposée : sans base, chaque ticket serait déclaré hors périmètre DÉFINITIVEMENT.
        logger.warning("Aucune documentation indexée : tickets mis en attente (voir /reglages).")
        return None
    min_similarity = config.relevance_threshold(settings.embedding_model) or None
    judge_below = config.relevance_judge_below(settings.embedding_model)

    def answer_fn(question: str):
        with RagSession() as rag_db:
            return rag_answer(
                rag_db, question, client_overlay=config.CLIENT_PROMPT_OVERLAY,
                embedder=embedder, generator=generator, min_similarity=min_similarity,
                judge_below=judge_below,
            )

    return answer_fn


def run_once(
    db: Session,
    client: GlpiClient,
    *,
    dry_run: bool | None = None,
    answer_fn=None,
    statuses: list[int] | None = None,
    limit: int | None = None,
) -> PollStats:
    dry_run = runtime_config.dry_run() if dry_run is None else dry_run
    is_private = runtime_config.followup_private()
    stats = PollStats()
    if answer_fn is None:
        answer_fn = _answer_fn_from_settings(db)
        if answer_fn is None:
            return stats
    statuses = statuses if statuses is not None else config.GLPI_TICKET_STATUS_FILTER

    tickets = client.list_tickets(statuses=statuses, limit=limit)
    categories: dict[int, str] = {}
    for ticket in tickets:
        stats.seen += 1
        tid = ticket["id"]

        if store.is_processed(db, tid, retry_dry_run=not dry_run):
            stats.already_processed += 1
            continue

        question = _plain_text(ticket)
        if not question:
            store.record(db, tid, status="skipped_empty")
            stats.skipped_empty += 1
            continue

        try:
            result = answer_fn(question)
            if getattr(result, "out_of_scope", False):
                # Documentation muette sur ce sujet : on se tait (rien dans GLPI, quel que
                # soit le mode), on marque le ticket comme traité et on note le sujet.
                similarity = getattr(result, "best_match_similarity", None)
                detail = None if similarity is None else f"similarité {similarity:.3f}"
                if getattr(result, "relevance_judged", None) is False:
                    detail = f"{detail}, procédure jugée hors sujet par l'IA"
                store.record(db, tid, status="out_of_scope", detail=detail)
                store.record_uncovered(
                    db, tid, title=ticket.get("name") or question[:120],
                    category=_category(client, ticket, categories), similarity=similarity,
                )
                stats.out_of_scope += 1
                logger.info("Ticket %s hors périmètre de la documentation : aucune suggestion.", tid)
                continue
            body = _compose_followup(result.suggestion)
        except Exception as exc:  # noqa: BLE001
            logger.exception("Ticket %s : échec génération de la suggestion", tid)
            store.record(db, tid, status="error", detail=str(exc))
            stats.errors += 1
            continue

        if dry_run:
            preview = {
                "ticket_id": tid,
                "itemtype": config.GLPI_FOLLOWUP_ITEMTYPE,
                "is_private": is_private,
                "content": body,
            }
            logger.info(
                "[DRY_RUN] ticket %s -> %s (is_private=%s), %d caractères — AUCUN appel GLPI.\n%s",
                tid, preview["itemtype"], preview["is_private"], len(body), body,
            )
            stats.would_post.append(preview)
            store.record(db, tid, status="dry_run", suggestion_chars=len(result.suggestion))
            stats.dry_run += 1
            continue

        created = client.add_followup(tid, body, is_private=is_private)
        store.record(
            db,
            tid,
            status="answered",
            followup_id=created.get("id"),
            suggestion_chars=len(result.suggestion),
        )
        stats.answered += 1

    logger.info(
        "Passage terminé : vus=%d déjà=%d répondus=%d dry_run=%d hors_périmètre=%d vides=%d erreurs=%d",
        stats.seen, stats.already_processed, stats.answered, stats.dry_run, stats.out_of_scope,
        stats.skipped_empty, stats.errors,
    )
    return stats
