"""Worker Jira Service Management : relève les demandes et dépose les suggestions.

  python -m glpi_connector.jira_worker            boucle toutes les POLL_INTERVAL_SECONDS
  python -m glpi_connector.jira_worker --once     un seul passage, puis bilan (démo)
  python -m glpi_connector.jira_worker --check    teste la connexion et la requête JQL

Indépendant du worker GLPI : les deux peuvent tourner côte à côte sur la même base
(tables d'état distinctes). Licence, mode à blanc et réglages IA sont partagés.
"""
import argparse
import logging
import sys
import time

from glpi_connector import config, jira_config, licensing, runtime_config
from glpi_connector.db import SessionLocal
from glpi_connector.jira_client import JiraClient, JiraError
from glpi_connector.jira_poller import run_once

logger = logging.getLogger("glpi_connector.jira_worker")


def build_client(settings: dict) -> JiraClient:
    return JiraClient(
        settings["url"], settings["token"], email=settings["email"],
        deployment=settings["deployment"], timeout=settings["timeout"],
    )


def check(settings: dict | None = None) -> int:
    """Connexion + requête JQL, sans rien écrire. Code de sortie 0 si tout va bien."""
    settings = settings or jira_config.jira_settings()
    absent = jira_config.missing(settings)
    if absent:
        print(f"Configuration Jira incomplète, variables manquantes : {', '.join(absent)}")
        return 2
    try:
        client = build_client(settings)
        me = client.myself()
        print(f"Connecté à {settings['url']} ({settings['deployment']}) en tant que "
              f"{me.get('displayName') or me.get('name') or '?'}.")
        issues = client.search_issues(settings["jql"], limit=settings["limit"])
    except JiraError as exc:
        print(f"Échec : {exc}")
        return 1
    print(f"Requête : {settings['jql']}")
    print(f"{len(issues)} demande(s) à examiner.")
    for issue in issues[:10]:
        print(f"  {issue['key']}  [{issue['status']}]  {issue['summary'][:80]}")
    return 0


def run_forever(*, _max_iterations: int | None = None, _sleep=time.sleep) -> None:
    """_max_iterations / _sleep : points d'injection pour les tests et pour --once."""
    settings = jira_config.jira_settings()
    logger.info("Démarrage worker Jira : %s (%s), intervalle=%ss, requête=%s",
                settings["url"] or "non configuré", settings["deployment"],
                config.POLL_INTERVAL_SECONDS, settings["jql"])
    iterations = 0
    logged: str | None = None
    while _max_iterations is None or iterations < _max_iterations:
        problem = licensing.licence_problem(runtime_config.load())
        absent = jira_config.missing(settings)
        if problem or absent:
            message = problem or f"Jira pas encore configuré ({', '.join(absent)})."
            if message != logged:
                logger.warning("%s Aucune demande traitée.", message)
                logged = message
        else:
            logged = None
            try:
                client = build_client(settings)
                with SessionLocal() as db:
                    stats = run_once(db, client, jql=settings["jql"], limit=settings["limit"])
                if _max_iterations == 1:
                    print(f"Bilan : vues={stats.seen} déjà traitées={stats.already_processed} "
                          f"suggestions déposées={stats.answered} simulées (mode à blanc)={stats.dry_run} "
                          f"hors documentation={stats.out_of_scope} vides={stats.skipped_empty} "
                          f"erreurs={stats.errors}")
            except JiraError:
                logger.exception("Erreur Jira : nouvel essai au prochain passage.")
            except Exception:  # noqa: BLE001
                logger.exception("Passage Jira en échec : nouvel essai au prochain cycle.")
        iterations += 1
        if _max_iterations is not None and iterations >= _max_iterations:
            break
        _sleep(config.POLL_INTERVAL_SECONDS)


def main(argv: list[str] | None = None) -> int:  # pragma: no cover -- point d'entrée
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    parser = argparse.ArgumentParser(prog="python -m glpi_connector.jira_worker")
    parser.add_argument("--once", action="store_true", help="un seul passage, puis bilan")
    parser.add_argument("--check", action="store_true", help="tester la connexion sans rien écrire")
    args = parser.parse_args(argv)
    if args.check:
        return check()
    from glpi_connector.bootstrap import init_schema
    init_schema()
    run_forever(_max_iterations=1 if args.once else None)
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
