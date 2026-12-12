#!/usr/bin/env bash
# Installation / démarrage en une commande de la passerelle Tiqia pour GLPI.
#
#   ./install.sh               première fois : pose les questions, crée .env, teste GLPI,
#                              démarre tout. Ensuite : vérifie la config et (re)démarre.
#   ./install.sh --reconfigure refait le questionnaire (l'ancien .env est sauvegardé)
#   ./install.sh --no-start    crée/valide .env et teste GLPI sans rien démarrer
#
# Prérequis : Docker avec le plugin compose (docker compose), curl, openssl (facultatif).
set -euo pipefail

cd "$(dirname "$0")"
ENV_FILE=".env"
RECONFIGURE=0
START=1
for arg in "$@"; do
  case "$arg" in
    --reconfigure) RECONFIGURE=1 ;;
    --no-start) START=0 ;;
    -h|--help) sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Option inconnue : $arg (voir --help)" >&2; exit 2 ;;
  esac
done

bold() { printf '\033[1m%s\033[0m\n' "$*"; }
ok()   { printf '  \033[32m✔\033[0m %s\n' "$*"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$*"; }
die()  { printf '  \033[31m✘\033[0m %s\n' "$*" >&2; exit 1; }

gen_secret() {
  if command -v openssl >/dev/null 2>&1; then openssl rand -hex 32
  else head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n'; fi
}

ask() {        # ask "Question" [défaut] -> REPLY
  local prompt="$1" default="${2:-}"
  if [ -n "$default" ]; then read -r -p "  $prompt [$default] : " REPLY; REPLY="${REPLY:-$default}"
  else read -r -p "  $prompt : " REPLY; fi
}
ask_secret() { # ask_secret "Question" -> REPLY (saisie masquée, obligatoire)
  REPLY=""
  while [ -z "$REPLY" ]; do read -r -s -p "  $1 : " REPLY; echo; done
}

env_get() { grep -E "^$1=" "$ENV_FILE" 2>/dev/null | tail -1 | cut -d= -f2- || true; }

# --- 1. Prérequis ------------------------------------------------------------------
bold "1/4 Vérification des prérequis"
command -v docker >/dev/null 2>&1 || die "Docker n'est pas installé : https://docs.docker.com/engine/install/"
docker compose version >/dev/null 2>&1 || die "Le plugin 'docker compose' est absent (paquet docker-compose-plugin)."
docker info >/dev/null 2>&1 || die "Docker ne répond pas (service arrêté, ou utilisateur hors du groupe 'docker')."
command -v curl >/dev/null 2>&1 || die "curl est requis."
ok "Docker $(docker version --format '{{.Server.Version}}'), $(docker compose version --short)"

# --- 2. Configuration ---------------------------------------------------------------
bold "2/4 Configuration ($ENV_FILE)"
if [ "$RECONFIGURE" = 1 ] && [ -f "$ENV_FILE" ]; then
  backup="$ENV_FILE.bak.$(date +%Y%m%d-%H%M%S)"
  cp "$ENV_FILE" "$backup"; ok "Ancienne configuration sauvegardée dans $backup"
fi

if [ ! -f "$ENV_FILE" ] || [ "$RECONFIGURE" = 1 ]; then
  echo "  Quelques questions pour connecter Tiqia à votre GLPI."
  echo
  ask "Adresse de GLPI, telle qu'on l'ouvre depuis ce serveur (ex. https://glpi.entreprise.local)" "${OLD_GLPI:-http://localhost:8080}"
  glpi="${REPLY%/}"
  case "$glpi" in */apirest.php) ;; *) glpi="$glpi/apirest.php" ;; esac
  ask_secret "Jeton d'application GLPI (App-Token, Configuration > Générale > API)"; app_token="$REPLY"
  ask_secret "Jeton d'API de l'utilisateur GLPI (Préférences > Clés d'accès distant)"; user_token="$REPLY"
  echo
  echo "  Fournisseur d'IA :  1) Mistral (UE)   2) Google Gemini"
  ask "Choix" "1"; provider="$REPLY"
  case "$provider" in
    2) ask_secret "Clé API Gemini"; llm_block="GEMINI_API_KEY=$REPLY
RAG_GENERATION_MODEL=gemini-3.5-flash-lite
RAG_EMBEDDING_MODEL=gemini-embedding-001
EMBEDDING_DIMENSION=1536" ;;
    *) ask_secret "Clé API Mistral"; llm_block="MISTRAL_API_KEY=$REPLY" ;;
  esac
  echo
  echo "  Mode à blanc : la passerelle prépare les suggestions mais n'écrit rien dans GLPI."
  ask "Écrire les suggestions dans GLPI dès maintenant ? (recommandé : non, testez d'abord) o/N" "N"
  case "$REPLY" in o|O|oui|y|Y) dry_run=false ;; *) dry_run=true ;; esac

  umask 077
  cat > "$ENV_FILE" <<EOF
# Configuration de la passerelle Tiqia pour GLPI -- générée par install.sh le $(date '+%Y-%m-%d %H:%M').
# Modifier ce fichier puis relancer : docker compose up -d

# --- GLPI -------------------------------------------------------------------------
# "localhost" est réécrit en host.docker.internal : vu depuis les conteneurs.
GLPI_URL=$(printf '%s' "$glpi" | sed -E 's#://(localhost|127\.0\.0\.1)([:/])#://host.docker.internal\2#')
GLPI_APP_TOKEN=$app_token
GLPI_USER_TOKEN=$user_token
# Statuts traités : 1=nouveau 2=en cours(attribué) 3=en cours(planifié) 4=en attente
GLPI_TICKET_STATUS_FILTER=1
POLL_INTERVAL_SECONDS=60

# --- Fournisseur d'IA -------------------------------------------------------------
$llm_block

# --- Comportement -----------------------------------------------------------------
# STRICT : seule la valeur "false" active l'écriture dans GLPI.
DRY_RUN=$dry_run
# Suggestions déposées en suivi PRIVÉ (visible des techniciens uniquement).
FOLLOWUP_IS_PRIVATE=true

# --- Secrets internes (générés, ne pas communiquer) ---------------------------------
GATEWAY_ADMIN_KEY=$(gen_secret)
POSTGRES_USER=glpi_gateway
POSTGRES_PASSWORD=$(gen_secret)
POSTGRES_DB=glpi_gateway
EOF
  ok "Configuration écrite dans $ENV_FILE (lisible par vous seul)"
else
  ok "Configuration existante conservée ($ENV_FILE). Pour la refaire : ./install.sh --reconfigure"
fi

# Validation (aussi pour un .env écrit à la main ou venant d'une ancienne version)
missing=()
for var in GLPI_URL GLPI_APP_TOKEN GLPI_USER_TOKEN POSTGRES_PASSWORD; do
  [ -n "$(env_get "$var")" ] || missing+=("$var")
done
if [ -z "$(env_get MISTRAL_API_KEY)" ] && [ -z "$(env_get GEMINI_API_KEY)" ]; then missing+=("MISTRAL_API_KEY ou GEMINI_API_KEY"); fi
[ ${#missing[@]} -eq 0 ] || die "Valeurs manquantes dans $ENV_FILE : ${missing[*]}"
if [ -z "$(env_get GATEWAY_ADMIN_KEY)" ]; then
  printf '\n# Clé de l API de contrôle (/admin/*), ajoutée par install.sh\nGATEWAY_ADMIN_KEY=%s\n' "$(gen_secret)" >> "$ENV_FILE"
  ok "Clé d'administration générée (GATEWAY_ADMIN_KEY)"
fi

# --- 3. Connexion à GLPI ----------------------------------------------------------
bold "3/4 Test de connexion à GLPI"
glpi_container="$(env_get GLPI_URL)"
glpi_host="$(printf '%s' "$glpi_container" | sed 's#host.docker.internal#localhost#')"
response="$(curl -sS --max-time 15 -H "App-Token: $(env_get GLPI_APP_TOKEN)" \
  -H "Authorization: user_token $(env_get GLPI_USER_TOKEN)" "$glpi_host/initSession" 2>&1 || true)"
session="$(printf '%s' "$response" | sed -n 's/.*"session_token" *: *"\([^"]*\)".*/\1/p')"
if [ -n "$session" ]; then
  curl -sS --max-time 10 -o /dev/null -H "App-Token: $(env_get GLPI_APP_TOKEN)" -H "Session-Token: $session" "$glpi_host/killSession" || true
  ok "GLPI répond et accepte les jetons ($glpi_host)"
else
  warn "Réponse de GLPI : $(printf '%s' "$response" | head -c 300)"
  die "Connexion GLPI impossible. Vérifiez l'adresse, que l'API REST et la « connexion avec un jeton externe » sont activées, et les deux jetons. Puis relancez ./install.sh (ou --reconfigure)."
fi

docs=$(find faq -maxdepth 1 -type f \( -iname '*.txt' -o -iname '*.pdf' -o -iname '*.docx' \) 2>/dev/null | wc -l | tr -d ' ')
if [ "$docs" = 0 ]; then
  mkdir -p faq
  warn "Aucun document dans ./faq : déposez-y vos procédures (.txt, .pdf, .docx) puis relancez."
else
  ok "$docs document(s) dans ./faq"
fi

if [ "$START" = 0 ]; then
  echo; ok "Configuration prête. Démarrage : ./install.sh   (ou docker compose up -d)"; exit 0
fi

# --- 4. Démarrage -----------------------------------------------------------------
bold "4/4 Démarrage (la première fois, la construction prend quelques minutes)"
docker compose up -d --build
echo -n "  Attente de la passerelle"
for _ in $(seq 1 60); do
  if curl -fsS --max-time 2 http://127.0.0.1:8000/health >/dev/null 2>&1; then echo; break; fi
  echo -n "."; sleep 3
done
curl -fsS --max-time 2 http://127.0.0.1:8000/health >/dev/null 2>&1 \
  || die "La passerelle ne répond pas. Diagnostic : docker compose ps ; docker compose logs"

sync_line="$(docker compose logs --no-log-prefix gateway-ingest 2>/dev/null | grep -E 'synchronisée|À corriger' | tail -5 || true)"
[ -n "$sync_line" ] && printf '%s\n' "$sync_line" | sed 's/^.*INFO\] [^:]*: /  /; s/^.*ERROR\] [^:]*: /  ✘ /'
ok "Passerelle démarrée"

echo
bold "C'est en place."
if [ "$(env_get DRY_RUN)" = "false" ]; then
  echo "  Mode RÉEL : les suggestions sont déposées en suivi privé dans les nouveaux tickets."
else
  echo "  Mode À BLANC : rien n'est écrit dans GLPI. Suggestions visibles avec :"
  echo "    docker compose logs -f gateway-worker"
  echo "  Pour écrire dans GLPI : mettre DRY_RUN=false dans .env puis : docker compose up -d"
fi
echo "  État :           curl -H \"X-Admin-Key: \$(grep ^GATEWAY_ADMIN_KEY= .env | cut -d= -f2)\" http://127.0.0.1:8000/admin/status"
echo "  Documentation :  déposez vos fichiers dans ./faq puis : docker compose run --rm gateway-ingest"
echo "  Arrêt :          docker compose down"
