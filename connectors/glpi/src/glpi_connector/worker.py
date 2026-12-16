"""Worker : relève les tickets GLPI toutes POLL_INTERVAL_SECONDS et dépose les suggestions.

Entrée : `python -m glpi_connector.worker`.

La configuration (GLPI, IA, mode à blanc) se fait dans le navigateur APRÈS le démarrage :
le worker attend donc sans planter tant que GLPI n'est pas renseigné, relit la
configuration à chaque passage, rouvre sa session GLPI si l'adresse ou les jetons
changent, et se relance (Docker le redémarre) si la base de données change.
"""
import logging
import sys
import time

from glpi_connector import config, licensing, runtime_config
from glpi_connector.bootstrap import init_schema
from glpi_connector.db import SessionLocal
from glpi_connector.glpi_client import GlpiClient, GlpiError
from glpi_connector.poller import run_once

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("glpi_connector.worker")


def _close(client: GlpiClient | None) -> None:
    if client is None:
        return
    try:
        client.kill_session()
    except Exception:  # noqa: BLE001 -- session déjà expirée côté GLPI
        logger.info("Fermeture de session GLPI ignorée (déjà expirée).")


def run_forever(*, _max_iterations: int | None = None, _sleep=time.sleep) -> None:
    """_max_iterations / _sleep : points d'injection pour les tests, pas pour la prod."""
    logger.info(
        "Démarrage worker GLPI — intervalle=%ss, statuts=%s, suivi=%s",
        config.POLL_INTERVAL_SECONDS, config.GLPI_TICKET_STATUS_FILTER, config.GLPI_FOLLOWUP_ITEMTYPE,
    )
    started_db_url = runtime_config.external_database_url()
    client: GlpiClient | None = None
    client_settings: dict | None = None
    waiting_logged = False
    licence_logged: str | None = None
    iterations = 0
    try:
        while _max_iterations is None or iterations < _max_iterations:
            data = runtime_config.load()
            if runtime_config.external_database_url(data) != started_db_url:
                logger.info("Base de données modifiée dans les réglages : redémarrage du worker.")
                _close(client)
                sys.exit(0)  # restart: unless-stopped relance le conteneur avec la nouvelle base

            glpi = runtime_config.glpi_settings(data)
            problem = licensing.licence_problem(data)
            if problem:
                if problem != licence_logged:
                    logger.warning("%s Aucun ticket traité.", problem)
                    licence_logged = problem
            elif not (glpi["url"] and glpi["app_token"] and glpi["user_token"]):
                licence_logged = None
                if not waiting_logged:
                    logger.info("GLPI pas encore configuré : en attente de l'assistant d'installation.")
                    waiting_logged = True
            else:
                waiting_logged = False
                licence_logged = None
                if glpi != client_settings:
                    _close(client)
                    client = GlpiClient(glpi["url"], glpi["app_token"], glpi["user_token"])
                    client_settings = glpi
                    try:
                        client.init_session()
                    except GlpiError:
                        logger.exception("Connexion à GLPI impossible — nouvel essai au prochain passage.")
                        client, client_settings = None, None
                if client is not None:
                    with SessionLocal() as db:
                        try:
                            run_once(db, client)
                        except GlpiError:
                            # Session expirée ou GLPI redémarré : on rouvrira une session.
                            logger.exception("Erreur GLPI — la session sera rouverte au prochain passage.")
                            _close(client)
                            client, client_settings = None, None
                        except Exception:  # noqa: BLE001
                            logger.exception("Passage du poller en échec — on réessaiera au prochain cycle.")
            iterations += 1
            if _max_iterations is not None and iterations >= _max_iterations:
                break
            _sleep(config.POLL_INTERVAL_SECONDS)
    finally:
        _close(client)


if __name__ == "__main__":  # pragma: no cover
    init_schema()
    run_forever()
