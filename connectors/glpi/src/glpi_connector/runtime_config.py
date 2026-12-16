"""Configuration saisie dans le navigateur (assistant /installation, page /reglages).

Stockée dans un fichier JSON (TIQIA_CONFIG_PATH, volume Docker `tiqia-config`), PAS en
base : l'assistant permet justement de choisir la base (intégrée ou PostgreSQL du client),
la configuration doit donc exister indépendamment d'elle.

Chaque valeur du fichier prime sur la variable d'environnement équivalente ; sans fichier,
tout retombe sur l'environnement (installations existantes, tests).

Clés :
  setup_code, setup_complete, admin_password_hash
  database : {"mode": "bundled" | "external", "url": ...}
  glpi     : {"url", "app_token", "user_token"}
  ai       : réglages IA (cf. glpi_connector.ai_settings.AiSettings)
  dry_run, followup_private
"""
from __future__ import annotations

import json
import os
import secrets
import tempfile
from pathlib import Path

CONFIG_PATH = Path(os.getenv("TIQIA_CONFIG_PATH", "/app/config/tiqia.json"))


def load() -> dict:
    try:
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save(data: dict) -> None:
    """Écriture atomique (fichier temporaire + rename), lisible par le seul propriétaire."""
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=CONFIG_PATH.parent, prefix=".tiqia-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        os.chmod(tmp, 0o600)
        os.replace(tmp, CONFIG_PATH)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def update(**values) -> dict:
    data = load()
    data.update(values)
    save(data)
    return data


def mtime() -> float:
    try:
        return CONFIG_PATH.stat().st_mtime
    except FileNotFoundError:
        return 0.0


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() != "false" if default else raw.strip().lower() == "true"


# --- Accès typés ---------------------------------------------------------------------
def glpi_settings(data: dict | None = None) -> dict:
    g = (data if data is not None else load()).get("glpi") or {}
    return {
        "url": g.get("url") or os.getenv("GLPI_URL", "").rstrip("/"),
        "app_token": g.get("app_token") or os.getenv("GLPI_APP_TOKEN", ""),
        "user_token": g.get("user_token") or os.getenv("GLPI_USER_TOKEN", ""),
    }


def dry_run(data: dict | None = None) -> bool:
    data = data if data is not None else load()
    if "dry_run" in data:
        return bool(data["dry_run"])
    # STRICT : seule la valeur littérale "false" désarme le dry-run.
    return os.getenv("DRY_RUN", "true").strip().lower() != "false"


def followup_private(data: dict | None = None) -> bool:
    data = data if data is not None else load()
    if "followup_private" in data:
        return bool(data["followup_private"])
    return os.getenv("FOLLOWUP_IS_PRIVATE", "true").lower() != "false"


def admin_password_hash(data: dict | None = None) -> str:
    data = data if data is not None else load()
    return data.get("admin_password_hash") or os.getenv("ADMIN_PASSWORD_HASH", "").strip()


def setup_complete(data: dict | None = None) -> bool:
    data = data if data is not None else load()
    if data.get("setup_complete"):
        return True
    # Installation antérieure à l'assistant, entièrement configurée par .env (y compris le
    # mot de passe admin) : déjà en service. Le mot de passe créé à l'étape 1 de l'assistant
    # (fichier) ne compte PAS ici, sinon un vieux GLPI_URL dans .env ferait sauter les
    # étapes suivantes.
    return bool(os.getenv("GLPI_URL") and os.getenv("ADMIN_PASSWORD_HASH", "").strip())


def ensure_setup_code() -> str:
    """Code à usage unique exigé par la 1re page de l'assistant (affiché par install.sh
    et dans les logs) : sans lui, n'importe qui sur le réseau pourrait prendre la main."""
    data = load()
    # install.sh fixe le code (TIQIA_SETUP_CODE) pour l'installateur ET le logiciel.
    wanted = os.getenv("TIQIA_SETUP_CODE", "").strip()
    if wanted and data.get("setup_code") != wanted and not data.get("setup_complete"):
        data["setup_code"] = wanted
        save(data)
    if not data.get("setup_code"):
        data["setup_code"] = f"{secrets.randbelow(10**8):08d}"
        save(data)
    return data["setup_code"]


# --- Base de données -------------------------------------------------------------------
def external_database_url(data: dict | None = None) -> str | None:
    db = (data if data is not None else load()).get("database") or {}
    return db.get("url") if db.get("mode") == "external" and db.get("url") else None


def apply_database_env() -> None:
    """À appeler AVANT d'importer glpi_connector.db / rag_core.db (fait dans
    glpi_connector/__init__.py) : bascule les deux connexions sur la base du client si
    l'assistant l'a choisie."""
    url = external_database_url()
    if url:
        os.environ["RAG_DATABASE_URL"] = url
        os.environ["CONNECTOR_DATABASE_URL"] = url
