"""Configuration du connecteur GLPI -- lue depuis l'environnement.

Defaults PRUDENTS (décision étape 3), en config jamais en dur :
  GLPI 10.x, ITILFollowup, is_private=true, préfixe "[Suggestion IA - à valider]",
  DRY_RUN=true (strict), RESPONSE_MODE=suggested (seul mode autorisé).
"""
import os

from dotenv import load_dotenv
from rag_core.prompt import AI_ASSISTANCE_DISCLOSURE_FR

load_dotenv()


def _int_list(raw: str) -> list[int]:
    return [int(x) for x in raw.replace(";", ",").split(",") if x.strip()]


# --- Accès API GLPI -------------------------------------------------------------------
GLPI_URL = os.getenv("GLPI_URL", "").rstrip("/")          # ex: https://glpi.client.local/apirest.php
GLPI_APP_TOKEN = os.getenv("GLPI_APP_TOKEN", "")
GLPI_USER_TOKEN = os.getenv("GLPI_USER_TOKEN", "")
GLPI_API_VERSION = os.getenv("GLPI_API_VERSION", "10")    # 10.x par défaut
GLPI_HTTP_TIMEOUT = float(os.getenv("GLPI_HTTP_TIMEOUT", "20"))

# --- Sélection des tickets à traiter ------------------------------------------------
# Statuts GLPI : 1=nouveau, 2=en cours (attribué), 3=en cours (planifié), 4=en attente,
# 5=résolu, 6=clos. Défaut prudent : uniquement les nouveaux.
GLPI_TICKET_STATUS_FILTER = _int_list(os.getenv("GLPI_TICKET_STATUS_FILTER", "1"))
GLPI_LIST_LIMIT = int(os.getenv("GLPI_LIST_LIMIT", "50"))

# --- Écriture du suivi -------------------------------------------------------------
# ITILFollowup en GLPI 10 ; une instance GLPI 9.5 mettrait "TicketFollowup".
GLPI_FOLLOWUP_ITEMTYPE = os.getenv("GLPI_FOLLOWUP_ITEMTYPE", "ITILFollowup")
# Suivi PRIVÉ par défaut : visible des agents, invisible du demandeur.
FOLLOWUP_IS_PRIVATE = os.getenv("FOLLOWUP_IS_PRIVATE", "true").lower() != "false"
SUGGESTION_PREFIX = os.getenv("SUGGESTION_PREFIX", "[Suggestion IA - à valider]")

# --- Comportement du poller -------------------------------------------------------
# STRICT : seule la valeur littérale "false" (insensible à la casse) désarme le dry-run.
# Toute autre valeur (vide, "0", faute de frappe...) => on reste en dry-run.
DRY_RUN = os.getenv("DRY_RUN", "true").strip().lower() != "false"

# Seul mode supporté : l'IA ne répond jamais en autonomie. Toute autre valeur = erreur.
RESPONSE_MODE = os.getenv("RESPONSE_MODE", "suggested").strip().lower()
if RESPONSE_MODE != "suggested":
    raise RuntimeError(
        f"RESPONSE_MODE={RESPONSE_MODE!r} non supporté. Seul 'suggested' est autorisé "
        "(l'IA ne répond jamais directement au client)."
    )

POLL_INTERVAL_SECONDS = int(os.getenv("POLL_INTERVAL_SECONDS", "60"))


def _threshold(raw: str) -> float:
    value = float(raw)
    if not 0.0 <= value <= 1.0:
        raise RuntimeError(f"RELEVANCE_THRESHOLD={raw!r} : attendu entre 0 et 1.")
    return value


# Couverture documentaire : similarité cosinus minimale (0-1) entre le ticket et le meilleur
# passage de la documentation pour rédiger une suggestion. En dessous, le ticket est « hors
# périmètre » : aucun appel au LLM, rien dans GLPI, sujet listé dans les réglages.
# L'échelle des similarités dépend du MODÈLE D'EMBEDDING : un seuil calibré pour l'un ne vaut
# rien pour un autre. D'où un seuil par modèle, mesuré avec
# `python -m glpi_connector.scripts.calibrer_seuil` sur de vrais tickets.
#   mistral-embed        : plancher 0.76 + zone grise jusqu'à 0.83 (cf. ci-dessous),
#                          calibré le 2026-12-14 sur 194 tickets. Les scores Mistral sont
#                          tassés (0.75-0.92) : documentés >= 0.807, mais des sujets non
#                          documentés jusqu'à 0.825 ; un seuil seul ne les sépare pas.
#                          Avec la zone grise (verdict à température 0, stable sur 3
#                          passages) : faux positifs 30 -> 8 tickets (seul « accès dossier
#                          RH » passe, cas limite), aucun sujet documenté perdu.
#   gemini-embedding-001 : 0.70, calibré le 2026-12-13 sur 192 tickets (couverts >= 0.711,
#                          non couverts <= 0.679). Fournisseur retiré de la passerelle.
# Modèle absent de la table (non calibré, ex. serveur d'IA local) : filtrage DÉSACTIVÉ
# (toujours rédiger), plutôt qu'un seuil d'un autre modèle qui pourrait tout écarter.
# RELEVANCE_THRESHOLD (0-1), s'il est défini, s'applique quel que soit le modèle ; 0 =
# toujours rédiger.
RELEVANCE_THRESHOLDS: dict[str, float] = {
    "mistral-embed": 0.76,
    "gemini-embedding-001": 0.70,
}
# Zone grise [plancher, borne) : score ambigu => un appel court au modèle de rédaction
# (OUI/NON : la procédure trouvée répond-elle au ticket ?) avant de rédiger. Au-dessus de
# la borne, rédaction directe ; en dessous du plancher, hors périmètre sans appel. Limitée
# aux modèles dont les scores se chevauchent. Désactivée si RELEVANCE_THRESHOLD est défini
# (seuil unique imposé).
RELEVANCE_JUDGE_BELOW: dict[str, float] = {
    "mistral-embed": 0.83,
}
_relevance_override = os.getenv("RELEVANCE_THRESHOLD", "").strip()
RELEVANCE_THRESHOLD: float | None = _threshold(_relevance_override) if _relevance_override else None


def relevance_threshold(embedding_model: str) -> float:
    """Seuil de couverture documentaire pour ce modèle d'embedding (0 = pas de filtrage)."""
    if RELEVANCE_THRESHOLD is not None:
        return RELEVANCE_THRESHOLD
    return RELEVANCE_THRESHOLDS.get(embedding_model, 0.0)


def relevance_judge_below(embedding_model: str) -> float | None:
    """Borne haute de la zone grise pour ce modèle, None = pas de contrôle par le modèle."""
    if RELEVANCE_THRESHOLD is not None:
        return None
    upper = RELEVANCE_JUDGE_BELOW.get(embedding_model)
    floor = RELEVANCE_THRESHOLDS.get(embedding_model, 0.0)
    return upper if upper is not None and floor and upper > floor else None

# Clé exigée (en-tête X-Admin-Key) sur /admin/* (audit sécurité 2026-12-05). Absente =
# routes admin FERMÉES (403) : on ne laisse jamais ces routes ouvertes par défaut.
GATEWAY_ADMIN_KEY = os.getenv("GATEWAY_ADMIN_KEY", "").strip()

# Dossier de documentation vu depuis le conteneur (le dossier réel du serveur est monté
# dessus par docker-compose, cf. TIQIA_DOCS_DIR) et catégorie rag_core associée.
KB_DOCS_DIR = os.getenv("KB_DOCS_DIR", "/app/faq")
KB_CATEGORY = os.getenv("KB_CATEGORY", "faq")

# Mention AI Act (art. 50) apposée à la suggestion, jointe au texte que l'agent relaie au
# client (cf. poller._compose_followup). Source unique de vérité = rag_core.prompt, pour
# ne pas dupliquer ce texte entre les deux packages. Vide = aucune (override par le client
# via AI_DISCLOSURE, ex. traduction ou formulation propre à l'installation).
AI_DISCLOSURE = os.getenv("AI_DISCLOSURE", AI_ASSISTANCE_DISCLOSURE_FR)

# --- Base d'état du connecteur (processed_tickets) -------------------------------
# Distincte de la base vectorielle rag_core (RAG_DATABASE_URL) et de celle de Tiqia.
CONNECTOR_DATABASE_URL = os.getenv("CONNECTOR_DATABASE_URL")

# Mono-tenant strict (1 installation = 1 client GLPI).
CONNECTOR_TENANT_ID = os.getenv(
    "CONNECTOR_TENANT_ID", "00000000-0000-0000-0000-000000000001"
)

# Surcouche prompt client transmise à rag_core (facultative).
CLIENT_PROMPT_OVERLAY = os.getenv("RAG_CLIENT_PROMPT_OVERLAY", "").strip() or None
