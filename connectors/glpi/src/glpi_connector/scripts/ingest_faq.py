"""Synchronise un dossier de documents (.txt, .pdf, .docx) vers la base de connaissances.

Idempotent (cf. glpi_connector.kb_sync) : peut tourner à chaque démarrage. Seuls les
fichiers nouveaux ou modifiés sont indexés ; les fichiers retirés du dossier sont retirés
de la base.

Usage :
    python -m glpi_connector.scripts.ingest_faq /app/faq --category faq
    python -m glpi_connector.scripts.ingest_faq /app/faq --no-prune   # ne retire rien

Code de sortie : 0 même si certains documents échouent (ils sont listés dans les logs),
pour ne jamais empêcher la passerelle de démarrer à cause d'un fichier illisible. Une base
injoignable, elle, fait échouer le script.
"""
import argparse
import logging
import sys
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("glpi_connector.scripts.ingest_faq")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Dossier contenant les documents à indexer")
    parser.add_argument(
        "--category", default=None,
        help="Catégorie rag_core (défaut : RAG_INGEST_DEFAULT_CATEGORY)",
    )
    parser.add_argument(
        "--no-prune", action="store_true",
        help="Ne pas retirer de la base les documents supprimés du dossier",
    )
    args = parser.parse_args()

    if not args.directory.is_dir():
        logger.warning("Dossier %s introuvable : aucune documentation indexée.", args.directory)
        return 0

    from rag_core.config import INGEST_DEFAULT_CATEGORY

    from glpi_connector.bootstrap import init_schema
    from glpi_connector.kb_sync import SUPPORTED_SUFFIXES, run_full_sync

    init_schema()
    category = args.category or INGEST_DEFAULT_CATEGORY
    try:
        report = run_full_sync(args.directory, category=category, prune=not args.no_prune)
    except Exception:  # noqa: BLE001 -- ex. API d'IA injoignable : la passerelle doit démarrer quand même
        logger.exception("Synchronisation de la documentation impossible pour l'instant (voir /reglages).")
        return 0
    if report is None:
        return 0

    if not (report.added or report.updated or report.unchanged or report.failed):
        logger.warning(
            "Aucun document (%s) dans %s : la passerelle répondra sans documentation.",
            ", ".join(SUPPORTED_SUFFIXES), args.directory,
        )
    logger.info("Base de connaissances synchronisée : %s.", report.summary())
    for source, error in report.failed.items():
        logger.error("À corriger : %s -- %s", source, error)
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
