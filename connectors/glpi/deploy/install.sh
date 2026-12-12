#!/usr/bin/env bash
# Installe la passerelle Tiqia pour GLPI. Toutes les questions sont posées dans le navigateur.
#
#   ./install.sh                         installer, reprendre une installation, ou redémarrer
#   ./install.sh --reinitialiser-admin   redéfinir le mot de passe des pages web (oubli)
#
# Déroulé : chargement du logiciel -> installateur web (licence, dossiers) -> démarrage du
# logiciel -> suite de l'installation dans le même onglet (compte, base, GLPI, IA...).
# Prérequis : Docker avec le plugin compose (docker compose) et curl.
set -euo pipefail

cd "$(dirname "$0")"
ENV_FILE=".env"
RESET_ADMIN=0
for arg in "$@"; do
  case "$arg" in
    --reinitialiser-admin) RESET_ADMIN=1 ;;
    -h|--help) sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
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
gen_code() { printf '%08d' "$(( $(od -An -N4 -tu4 /dev/urandom | tr -d ' ') % 100000000 ))"; }
env_get() { grep -E "^$1=" "$ENV_FILE" 2>/dev/null | tail -1 | cut -d= -f2- || true; }
env_set() {   # remplace ou ajoute KEY=valeur dans .env
  local key="$1" value="$2" tmp
  tmp="$(mktemp "$ENV_FILE.XXXX")"
  grep -vE "^$key=" "$ENV_FILE" > "$tmp" 2>/dev/null || true
  printf '%s=%s\n' "$key" "$value" >> "$tmp"
  chmod 600 "$tmp"; mv "$tmp" "$ENV_FILE"
}
env_default() { [ -n "$(env_get "$1")" ] || env_set "$1" "$2"; }
port() { env_get TIQIA_HTTP_PORT | grep . || echo 8000; }
server_address() {
  local ip; ip="$(hostname -I 2>/dev/null | awk '{print $1}')"; echo "${ip:-adresse-du-serveur}"
}
# Exécute du Python dans le logiciel pour lire le fichier de configuration (volume tiqia-config).
config_py() {
  docker compose run --rm --no-deps -T --entrypoint python gateway-web -c \
    "from glpi_connector import runtime_config as r; d = r.load(); $1" 2>/dev/null | tail -1 || true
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

bold "1/4 Vérification des prérequis"
command -v docker >/dev/null 2>&1 || die "Docker n'est pas installé : https://docs.docker.com/engine/install/"
docker compose version >/dev/null 2>&1 || die "Le plugin 'docker compose' est absent (paquet docker-compose-plugin)."
docker info >/dev/null 2>&1 || die "Docker ne répond pas (service arrêté, ou utilisateur hors du groupe 'docker')."
command -v curl >/dev/null 2>&1 || die "curl est requis."
ok "Docker $(docker version --format '{{.Server.Version}}'), compose $(docker compose version --short)"

bold "2/4 Chargement du logiciel"
if [ ! -f "$ENV_FILE" ]; then
  (umask 077; printf '# Paramètres techniques de Tiqia -- gérés par install.sh et l installateur web.\n' > "$ENV_FILE")
fi
chmod 600 "$ENV_FILE"
version="$(cat VERSION 2>/dev/null || echo local)"
env_set TIQIA_VERSION "$version"
env_default POSTGRES_USER glpi_gateway
env_default POSTGRES_DB glpi_gateway
env_default POSTGRES_PASSWORD "$(gen_secret)"
env_default GATEWAY_ADMIN_KEY "$(gen_secret)"
env_default TIQIA_SETUP_CODE "$(gen_code)"
env_default TIQIA_HTTP_PORT 8000
env_default TIQIA_DATA_DIR ./donnees
env_default TIQIA_DOCS_DIR ./documentation
if ls images/*.tar.gz >/dev/null 2>&1; then
  if docker image inspect "tiqia-glpi-gateway:$version" >/dev/null 2>&1; then
    ok "Logiciel $version déjà chargé"
  else
    for archive in images/*.tar.gz; do
      printf '  Chargement de %s…\n' "$(basename "$archive")"
      gunzip -c "$archive" | docker load >/dev/null
    done
    ok "Logiciel $version chargé"
  fi
else
  docker compose build >/dev/null && ok "Logiciel construit depuis les sources (version de développement)"
fi
mkdir -p "$(env_get TIQIA_DOCS_DIR)"

step="$(config_py 'print(d.get("setup_step", 0))')"
if [ "${step:-0}" -lt 2 ] 2>/dev/null; then
  url="http://$(server_address):$(port)"
  bold "3/4 Installation dans le navigateur"
  echo
  echo "    Ouvrez : $url/installation"
  echo "    Code   : $(env_get TIQIA_SETUP_CODE)"
  echo
  echo "  Ce terminal attend la fin des deux premières étapes (licence, dossiers)."
  echo "  Ne le fermez pas. Ctrl+C pour annuler."
  if ! docker compose --profile installateur run --rm --service-ports installateur > installateur.log 2>&1; then
    tail -5 installateur.log | sed 's/^/    /' >&2
    die "L'installateur s'est arrêté avant la fin (journal complet : installateur.log). Relancez ./install.sh pour reprendre."
  fi
  data_dir="$(config_py 'print((d.get("locations") or {}).get("data_dir", ""))')"
  docs_dir="$(config_py 'print((d.get("locations") or {}).get("docs_dir", ""))')"
  [ -n "$data_dir" ] && env_set TIQIA_DATA_DIR "$data_dir"
  [ -n "$docs_dir" ] && env_set TIQIA_DOCS_DIR "$docs_dir"
  ok "Licence acceptée. Données : $(env_get TIQIA_DATA_DIR)   Documentation : $(env_get TIQIA_DOCS_DIR)"
else
  bold "3/4 Installation déjà commencée : reprise"
fi
mkdir -p "$(env_get TIQIA_DATA_DIR)" "$(env_get TIQIA_DOCS_DIR)" \
  || die "Impossible de créer les dossiers choisis (droits ?). Créez-les puis relancez ./install.sh"

bold "4/4 Démarrage du logiciel"
docker compose up -d >/dev/null 2>&1 || { docker compose up -d; die "Échec du démarrage (voir ci-dessus)."; }
printf '  Attente'
for _ in $(seq 1 60); do
  if curl -fsS --max-time 2 "http://127.0.0.1:$(port)/health" >/dev/null 2>&1; then echo; break; fi
  printf '.'; sleep 3
done
health="$(curl -fsS --max-time 2 "http://127.0.0.1:$(port)/health" 2>/dev/null)" \
  || die "Le logiciel ne répond pas. Diagnostic : docker compose ps ; docker compose logs gateway-web"
ok "Tiqia démarré"
echo
url="http://$(server_address):$(port)"
if printf '%s' "$health" | grep -q '"setup_complete":true'; then
  bold "Tiqia est en service. Réglages : $url/reglages"
else
  bold "Poursuivez dans votre navigateur (la page se met à jour toute seule) : $url/installation"
fi
echo "  Déposez vos procédures (.txt, .pdf, .docx) dans : $(env_get TIQIA_DOCS_DIR)"
