"""Installateur web lancé par install.sh AVANT le logiciel (étapes licence et emplacement).

    docker compose --profile installateur run --rm --service-ports installateur

Sans base de données : il enregistre la licence et les dossiers choisis dans le fichier de
configuration (volume tiqia-config), puis s'arrête de lui-même. install.sh recopie les
dossiers dans .env et démarre le logiciel sur le même port ; le navigateur enchaîne.
"""
import logging
import os

os.environ.setdefault("TIQIA_PREINSTALL", "1")

from fastapi import FastAPI  # noqa: E402

from glpi_connector import runtime_config  # noqa: E402
from glpi_connector.web import router  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
app = FastAPI(title="Installateur Tiqia", docs_url=None, redoc_url=None, openapi_url=None)
app.include_router(router)
runtime_config.ensure_setup_code()


@app.get("/health")
def health() -> dict:
    return {"status": "preinstall"}
