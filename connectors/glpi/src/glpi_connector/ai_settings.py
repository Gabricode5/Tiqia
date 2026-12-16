"""Réglages de l'IA, choisis APRÈS l'installation (page /reglages).

Deux modes :
  - "api"   : fournisseur cloud européen (Mistral), clé API du client ;
  - "local" : le SERVEUR D'IA DU CLIENT (Ollama, vLLM, LM Studio... API compatible OpenAI),
              joint par son adresse. Aucune donnée ne quitte alors le réseau du client.

Les réglages saisis dans le navigateur (fichier de configuration, cf. runtime_config)
priment sur le .env. Sans
réglage enregistré, on retombe sur les variables d'environnement historiques
(MISTRAL_API_KEY + RAG_*_MODEL) pour que les installations existantes continuent de
tourner sans rien toucher.

Promesse « IA européenne » : seuls les fournisseurs de API_PROVIDERS sont acceptés. Gemini
(Google) a été retiré le 2026-12-14 ; un réglage Gemini encore enregistré est refusé
(AiNotConfigured) jusqu'au choix de Mistral ou d'un serveur local.

Changer de modèle d'embedding rend la base vectorielle incompatible (dimension et espace
différents) : ensure_index_matches la vide et force une réindexation complète.
"""
from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

from sqlalchemy import text
from sqlalchemy.orm import Session

from glpi_connector.models import GatewaySetting, IngestedSource

logger = logging.getLogger(__name__)

MODE_API = "api"
MODE_LOCAL = "local"
API_PROVIDERS = {
    # fournisseur : (modèle de génération par défaut, modèle d'embedding par défaut)
    "mistral": ("mistral-small-latest", "mistral-embed"),
}
LOCAL_DEFAULT_URL = "http://host.docker.internal:11434/v1"

KEY_AI = "ai"
KEY_KB_SIGNATURE = "kb_signature"
KEY_KB_STATUS = "kb_status"


class AiNotConfigured(RuntimeError):
    """Aucune IA utilisable : la passerelle attend un réglage sur /reglages."""


@dataclass
class AiSettings:
    mode: str = ""                      # "api" | "local" | "" (non configuré)
    provider: str = ""                  # mode api : une clé de API_PROVIDERS
    api_key: str = ""                   # mode api
    local_url: str = ""                 # mode local : ex. http://serveur-ia:11434/v1
    local_api_key: str = ""             # mode local, facultatif (vLLM avec --api-key...)
    generation_model: str = ""
    embedding_model: str = ""
    embedding_dimension: int | None = None   # mesurée pour le mode local
    source: str = field(default="none", compare=False)  # "page" | "env" | "none"

    @property
    def configured(self) -> bool:
        if self.mode == MODE_API:
            return bool(self.provider in API_PROVIDERS and self.api_key and self.generation_model and self.embedding_model)
        if self.mode == MODE_LOCAL:
            return bool(self.local_url and self.generation_model and self.embedding_model and self.embedding_dimension)
        return False

    @property
    def provider_name(self) -> str:
        """Nom de fournisseur pour rag_core.llm.factory ("local" pour le serveur du client)."""
        return "local" if self.mode == MODE_LOCAL else self.provider

    def label(self) -> str:
        if self.mode == MODE_LOCAL:
            return f"Serveur IA local ({self.local_url}) : {self.generation_model} / {self.embedding_model}"
        if self.mode == MODE_API:
            return f"API {self.provider.capitalize()} : {self.generation_model} / {self.embedding_model}"
        return "Non configurée"


# --- Stockage --------------------------------------------------------------------
def _get(db: Session, key: str):
    row = db.get(GatewaySetting, key)
    return json.loads(row.value) if row else None


def _set(db: Session, key: str, value) -> None:
    row = db.get(GatewaySetting, key)
    payload = json.dumps(value, ensure_ascii=False)
    if row is None:
        db.add(GatewaySetting(key=key, value=payload))
    else:
        row.value = payload
    db.commit()


def _settings_from_env() -> AiSettings:
    gen = os.getenv("RAG_GENERATION_MODEL", "").strip()
    emb = os.getenv("RAG_EMBEDDING_MODEL", "").strip()
    for provider, (default_gen, default_emb) in API_PROVIDERS.items():
        key = os.getenv(f"{provider.upper()}_API_KEY", "").strip()
        if not key:
            continue
        # RAG_*_MODEL ne vaut que s'il désigne un modèle de CE fournisseur.
        if (gen or emb) and not (gen.startswith(provider) or emb.startswith(provider)):
            continue
        return AiSettings(
            mode=MODE_API, provider=provider, api_key=key,
            generation_model=gen or default_gen, embedding_model=emb or default_emb, source="env",
        )
    return AiSettings(source="none")


def load_ai_settings(db: Session | None = None) -> AiSettings:
    """`db` ignoré (conservé pour compatibilité d'appel) : les réglages IA vivent dans le
    fichier de configuration."""
    from glpi_connector import runtime_config

    stored = runtime_config.load().get(KEY_AI)
    if stored:
        known = {k: v for k, v in stored.items() if k in AiSettings.__dataclass_fields__ and k != "source"}
        return AiSettings(**known, source="page")
    return _settings_from_env()


def save_ai_settings(settings: AiSettings) -> None:
    from glpi_connector import runtime_config

    data = asdict(settings)
    data.pop("source", None)
    runtime_config.update(**{KEY_AI: data})


# --- Construction ----------------------------------------------------------------
def build_ai(settings: AiSettings, *, timeout: float | None = None):
    """Retourne (embedder, generator) rag_core, ou lève AiNotConfigured."""
    if settings.mode == MODE_API and settings.provider and settings.provider not in API_PROVIDERS:
        raise AiNotConfigured(
            f"Le fournisseur {settings.provider} n'est plus pris en charge : choisissez Mistral "
            "ou un serveur d'IA local sur la page /reglages."
        )
    if not settings.configured:
        raise AiNotConfigured("IA non configurée : rendez-vous sur la page /reglages.")
    from rag_core.llm.factory import build_embedder, build_generator

    if settings.mode == MODE_LOCAL:
        common = {"api_key": settings.local_api_key or None, "api_url": settings.local_url, "timeout": timeout}
    else:
        common = {"api_key": settings.api_key, "api_url": None, "timeout": timeout}
    embedder = build_embedder(
        settings.provider_name, settings.embedding_model, dimension=settings.embedding_dimension, **common,
    )
    generator = build_generator(settings.provider_name, settings.generation_model, **common)
    return embedder, generator


def embedding_signature(settings: AiSettings, dimension: int) -> str:
    """Identifie l'espace vectoriel de la base : deux modèles différents = incompatibles."""
    return f"{settings.provider_name}:{settings.embedding_model}:{dimension}"


# --- Base vectorielle alignée sur le modèle d'embedding ----------------------------
def ensure_index_matches(rag_db: Session, state_db: Session, signature: str, dimension: int) -> bool:
    """Vide la base vectorielle si elle a été construite avec un autre modèle d'embedding.

    Retourne True si la base a été vidée (une réindexation complète doit suivre).
    Installation existante sans signature : on l'adopte si la dimension correspond.
    """
    stored = _get(state_db, KEY_KB_SIGNATURE)
    foreign = sum(n for dim, n in vector_dimensions(rag_db).items() if dim != dimension)
    if stored == signature and not foreign:
        return False
    if stored is None and not foreign:   # installation antérieure aux signatures : adoptée
        _set(state_db, KEY_KB_SIGNATURE, signature)
        return False
    logger.warning(
        "Modèle d'embedding changé (%s -> %s, %d vecteur(s) d'une autre dimension) : la base de "
        "connaissances est vidée et sera réindexée.", stored, signature, foreign,
    )
    rag_db.execute(text("TRUNCATE TABLE knowledge_chunk RESTART IDENTITY"))
    # Colonne sans dimension figée (cf. rag_core.models) : nécessaire pour les bases
    # créées avant, dont la colonne était typée vector(N).
    rag_db.execute(text("ALTER TABLE knowledge_chunk ALTER COLUMN embedding TYPE vector"))
    rag_db.commit()
    state_db.query(IngestedSource).delete()
    state_db.commit()
    _set(state_db, KEY_KB_SIGNATURE, signature)
    return True


def vector_dimensions(rag_db: Session) -> dict[int, int]:
    """{dimension: nombre de passages} de la base vectorielle. Une base saine n'a qu'une
    dimension, celle du modèle courant : en voir deux = vecteurs d'un autre modèle."""
    rows = rag_db.execute(
        text("SELECT vector_dims(embedding), count(*) FROM knowledge_chunk GROUP BY 1")
    ).all()
    return {int(dim): int(n) for dim, n in rows}


def get_kb_status(db: Session) -> dict:
    return _get(db, KEY_KB_STATUS) or {"state": "idle"}


def set_kb_status(db: Session, state: str, message: str = "", report: dict | None = None) -> None:
    status = {"state": state, "message": message, "updated_at": datetime.now(timezone.utc).isoformat()}
    previous = get_kb_status(db)
    status["last_report"] = report if report is not None else previous.get("last_report")
    _set(db, KEY_KB_STATUS, status)


def current_signature(db: Session) -> str | None:
    """Signature du modèle d'embedding avec lequel la base actuelle a été construite."""
    return _get(db, KEY_KB_SIGNATURE)


def index_ready(db: Session, signature: str) -> bool:
    """Le worker ne traite les tickets que sur une base construite avec le bon modèle."""
    return _get(db, KEY_KB_SIGNATURE) == signature and get_kb_status(db).get("state") != "running"
