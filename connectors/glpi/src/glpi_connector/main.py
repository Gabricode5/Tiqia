"""API du connecteur (health check Render + admin).

  GET  /installation  -> assistant d'installation (1er lancement), /reglages ensuite
  GET  /health        -> état + dry_run (exempté de tout, pour le health check)
  GET  /admin/status  -> compteurs processed_tickets          (en-tête X-Admin-Key requis)
  POST /admin/poll     -> déclenche UN passage run_once (respecte DRY_RUN, X-Admin-Key requis)
"""
import hmac
import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException
from sqlalchemy.orm import Session

from glpi_connector import config, runtime_config, store
from glpi_connector.bootstrap import init_schema
from glpi_connector.db import get_session
from glpi_connector.glpi_client import GlpiClient
from glpi_connector.poller import run_once
from glpi_connector.web import router as web_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    # Hors de l'import du module : TestClient(app) sans `with` ne déclenche pas le
    # lifespan ASGI, donc /health (et les tests) restent utilisables sans base réelle.
    init_schema()
    if not runtime_config.setup_complete():
        code = runtime_config.ensure_setup_code()
        logger.info("=" * 64)
        logger.info("Installation à terminer dans le navigateur : http://<adresse-du-serveur>:8000/installation")
        logger.info("Code d'installation : %s", code)
        logger.info("=" * 64)
    yield


app = FastAPI(title="Passerelle Tiqia pour GLPI", version="0.2.0", lifespan=_lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(web_router)


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "dry_run": runtime_config.dry_run(),
        "response_mode": config.RESPONSE_MODE,
        "followup_itemtype": config.GLPI_FOLLOWUP_ITEMTYPE,
        "followup_is_private": runtime_config.followup_private(),
        "setup_complete": runtime_config.setup_complete(),
    }


def require_admin_key(x_admin_key: str | None = Header(default=None)) -> None:
    """Garde des routes /admin/* (audit sécurité 2026-12-05) : elles étaient ouvertes à
    tout le réseau du client. Sans GATEWAY_ADMIN_KEY configurée, elles restent fermées."""
    expected = config.GATEWAY_ADMIN_KEY
    if not expected or not x_admin_key or not hmac.compare_digest(x_admin_key.encode(), expected.encode()):
        raise HTTPException(status_code=403, detail="Clé d'administration invalide ou absente (en-tête X-Admin-Key).")


@app.get("/admin/status", dependencies=[Depends(require_admin_key)])
def admin_status(db: Session = Depends(get_session)) -> dict:
    return {"dry_run": runtime_config.dry_run(), "processed": store.counts_by_status(db)}


@app.post("/admin/poll", dependencies=[Depends(require_admin_key)])
def admin_poll(db: Session = Depends(get_session)) -> dict:
    glpi = runtime_config.glpi_settings()
    if not glpi["url"]:
        raise HTTPException(status_code=409, detail="GLPI n'est pas encore configuré (assistant /installation).")
    client = GlpiClient(glpi["url"], glpi["app_token"], glpi["user_token"])
    with client:
        stats = run_once(db, client)
    return {
        "dry_run": runtime_config.dry_run(),
        "seen": stats.seen,
        "already_processed": stats.already_processed,
        "answered": stats.answered,
        "dry_run_previews": len(stats.would_post),
        "skipped_empty": stats.skipped_empty,
        "errors": stats.errors,
    }
