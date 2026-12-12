#!/usr/bin/env bash
# Démarre la passerelle Tiqia pour GLPI, puis indique où terminer l'installation dans le
# navigateur. Aucune question ici : tout se règle sur les pages web.
#
#   ./install.sh                         installe / met à jour et démarre
#   ./install.sh --reinitialiser-admin   redéfinit le mot de passe des pages web (oubli)
#
# Prérequis : Docker avec le plugin compose (docker compose) et curl.
set -euo pipefail

cd "$(dirname "$0")"
ENV_FILE=".env"
RESET_ADMIN=0
for arg in "$@"; do
  case "$arg" in
    --reinitialiser-admin) RESET_ADMIN=1 ;;
    -h|--help) sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Option inconnue : $arg (voir --help)" >&2; exit 2 ;;
  esac
done

bold() { printf '\033[1m%s\033[0m\n' "$*"; }
ok()   { printf '  \033[32m✔\033[0m %s\n' "$*"; }
die()  { printf '  \033[31m✘\033[0m %s\n' "$*" >&2; exit 1; }
gen_secret() {
  if command -v openssl >/dev/null 2>&1; then openssl rand -hex 32
  else head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n'; fi
}
env_get() { grep -E "^$1=" "$ENV_FILE" 2>/dev/null | tail -1 | cut -d= -f2- || true; }
env_default() {   # ajoute KEY=valeur au .env si la clé est absente
  [ -n "$(env_get "$1")" ] || printf '%s=%s\n' "$1" "$2" >> "$ENV_FILE"
}
port() { env_get TIQIA_HTTP_PORT | grep . || echo 8000; }
server_address() {
  local ip
  ip="$(hostname -I 2>/dev/null | awk '{print $1}')"
  echo "${ip:-adresse-du-serveur}"
}

if [ "$RESET_ADMIN" = 1 ]; then
  docker compose ps --status running gateway-web --quiet | grep -q . \
    || die "La passerelle n'est pas démarrée : lancez d'abord ./install.sh"
  read -r -s -p "  Nouveau mot de passe administrateur (10 caractères minimum) : " pw; echo
  read -r -s -p "  Confirmation : " pw2; echo
  [ "$pw" = "$pw2" ] || die "Les deux mots de passe ne correspondent pas."
  printf '%s' "$pw" | docker compose exec -T gateway-web python -m glpi_connector.scripts.reset_admin
  exit 0
fi

bold "1/3 Vérification des prérequis"
command -v docker >/dev/null 2>&1 || die "Docker n'est pas installé : https://docs.docker.com/engine/install/"
docker compose version >/dev/null 2>&1 || die "Le plugin 'docker compose' est absent (paquet docker-compose-plugin)."
docker info >/dev/null 2>&1 || die "Docker ne répond pas (service arrêté, ou utilisateur hors du groupe 'docker')."
command -v curl >/dev/null 2>&1 || die "curl est requis."
ok "Docker $(docker version --format '{{.Server.Version}}'), compose $(docker compose version --short)"

bold "2/3 Préparation"
if [ ! -f "$ENV_FILE" ]; then
  (umask 077; printf '# Paramètres techniques de la passerelle Tiqia -- générés par install.sh.\n# La configuration fonctionnelle (GLPI, IA, base...) se fait dans le navigateur.\n' > "$ENV_FILE")
  ok "Fichier $ENV_FILE créé"
fi
chmod 600 "$ENV_FILE"
env_default POSTGRES_USER glpi_gateway
env_default POSTGRES_DB glpi_gateway
env_default POSTGRES_PASSWORD "$(gen_secret)"
env_default GATEWAY_ADMIN_KEY "$(gen_secret)"
env_default TIQIA_HTTP_PORT 8000
env_default TIQIA_DATA_DIR ./donnees
env_default TIQIA_DOCS_DIR ./documentation
mkdir -p "$(env_get TIQIA_DATA_DIR)" "$(env_get TIQIA_DOCS_DIR)"
ok "Données : $(env_get TIQIA_DATA_DIR)   Documentation : $(env_get TIQIA_DOCS_DIR)"

bold "3/3 Démarrage (la première fois, la construction prend quelques minutes)"
docker compose up -d --build
printf '  Attente de la passerelle'
for _ in $(seq 1 60); do
  if curl -fsS --max-time 2 "http://127.0.0.1:$(port)/health" >/dev/null 2>&1; then echo; break; fi
  printf '.'; sleep 3
done
health="$(curl -fsS --max-time 2 "http://127.0.0.1:$(port)/health" 2>/dev/null)" \
  || die "La passerelle ne répond pas. Diagnostic : docker compose ps ; docker compose logs gateway-web"
ok "Passerelle démarrée"

echo
url="http://$(server_address):$(port)"
if printf '%s' "$health" | grep -q '"setup_complete":true'; then
  bold "Tiqia est en service."
  echo "  Réglages : $url/reglages"
else
  code="$(docker compose exec -T gateway-web python -c 'from glpi_connector import runtime_config as r; print(r.ensure_setup_code())')"
  bold "Terminez l'installation dans votre navigateur :"
  echo
  echo "    Adresse : $url/installation"
  echo "    Code    : $code"
  echo
  echo "  Préparez : l'adresse de votre GLPI et ses deux jetons d'API, puis votre choix d'IA"
  echo "  (clé Mistral ou Gemini, ou adresse de votre serveur IA local)."
fi
echo "  Déposez vos procédures (.txt, .pdf, .docx) dans : $(env_get TIQIA_DOCS_DIR)"
