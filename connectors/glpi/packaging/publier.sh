#!/usr/bin/env bash
# Publie une version de Tiqia pour GLPI sur le stockage objet (Scaleway, Paris), côté ÉDITEUR.
#
#   connectors/glpi/packaging/publier.sh                 publie la version de connectors/glpi/VERSION
#   connectors/glpi/packaging/publier.sh 1.2.0           publie cette version
#   connectors/glpi/packaging/publier.sh --init          une seule fois : CORS du bucket (page du site)
#
# Options : --config fichier (défaut ~/.config/tiqia/telechargement.env), --force (réécrire une
#           version déjà publiée : à éviter, un client a pu télécharger l'ancienne).
#
# Envoie, en lecture publique :
#   tiqia-glpi-<version>.zip          paquet générique (SANS licence), construit s'il manque
#   tiqia-glpi-<version>.zip.sha256   empreinte, vérifiable par « sha256sum -c »
#   latest.json                       version courante, lue par tiqia.fr/telecharger
# puis vérifie le téléchargement en ligne de commande (curl -fLO), comme le fera le client.
# Outil S3 : « aws » s'il est installé, sinon l'image Docker amazon/aws-cli.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
CONFIG="$HOME/.config/tiqia/telechargement.env"
VERSION="" INIT=0 FORCE=0
while [ $# -gt 0 ]; do
  case "$1" in
    --config) CONFIG="${2:?}"; shift 2 ;;
    --init) INIT=1; shift ;;
    --force) FORCE=1; shift ;;
    -h|--help) sed -n '2,17p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*) echo "Option inconnue : $1 (voir --help)" >&2; exit 2 ;;
    *) VERSION="$1"; shift ;;
  esac
done
die() { printf '✘ %s\n' "$*" >&2; exit 1; }
ok() { printf '✔ %s\n' "$*"; }

[ -r "$CONFIG" ] || die "Configuration introuvable : $CONFIG (modèle : connectors/glpi/packaging/telechargement.env.example)"
set -a; . "$CONFIG"; set +a
: "${SCW_ACCESS_KEY:?SCW_ACCESS_KEY manquant dans $CONFIG}" "${SCW_SECRET_KEY:?SCW_SECRET_KEY manquant dans $CONFIG}"
: "${TIQIA_BUCKET:?}" "${TIQIA_DOWNLOAD_BASE_URL:?}"
REGION="${TIQIA_S3_REGION:-fr-par}"
ENDPOINT="${TIQIA_S3_ENDPOINT:-https://s3.$REGION.scw.cloud}"
BASE="${TIQIA_DOWNLOAD_BASE_URL%/}"

# Appel S3. Les vérifications d'intégrité automatiques des versions récentes d'aws-cli ne sont
# pas toutes acceptées par les stockages compatibles S3 : seulement quand l'API l'exige.
s3() {
  local env=(AWS_ACCESS_KEY_ID="$SCW_ACCESS_KEY" AWS_SECRET_ACCESS_KEY="$SCW_SECRET_KEY"
             AWS_DEFAULT_REGION="$REGION" AWS_REQUEST_CHECKSUM_CALCULATION=when_required
             AWS_RESPONSE_CHECKSUM_VALIDATION=when_required)
  if command -v aws >/dev/null 2>&1; then
    env "${env[@]}" aws --endpoint-url "$ENDPOINT" "$@"
  else
    local flags=(); for kv in "${env[@]}"; do flags+=(-e "$kv"); done
    docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp "${flags[@]}" \
      -v "$WORK":/work -w /work amazon/aws-cli --endpoint-url "$ENDPOINT" "$@"
  fi
}
# Dossier de travail sous dist/ (et non /tmp) : Docker Desktop ne monte que les dossiers partagés.
mkdir -p "$ROOT/dist"
WORK="$(mktemp -d "$ROOT/dist/.publication.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT

if [ "$INIT" = 1 ]; then
  python3 - "${TIQIA_SITE_ORIGINS:-https://tiqia.fr https://www.tiqia.fr}" > "$WORK/cors.json" <<'PY'
import json, sys
print(json.dumps({"CORSRules": [{"AllowedOrigins": sys.argv[1].split(), "AllowedMethods": ["GET", "HEAD"],
                                 "AllowedHeaders": ["*"], "MaxAgeSeconds": 3600}]}))
PY
  if command -v aws >/dev/null 2>&1; then cors_file="$WORK/cors.json"; else cors_file=/work/cors.json; fi
  s3 s3api put-bucket-cors --bucket "$TIQIA_BUCKET" --cors-configuration "file://$cors_file"
  ok "CORS du bucket $TIQIA_BUCKET : lecture autorisée depuis ${TIQIA_SITE_ORIGINS:-https://tiqia.fr https://www.tiqia.fr}"
  [ -n "$VERSION" ] || exit 0
fi

VERSION="${VERSION:-$(cat "$ROOT/connectors/glpi/VERSION")}"
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "Version invalide : $VERSION"
NAME="tiqia-glpi-$VERSION.zip"
ZIP="$ROOT/dist/$NAME"
if [ ! -f "$ZIP" ]; then
  echo "Paquet $NAME absent : construction (plusieurs minutes)"
  "$ROOT/connectors/glpi/packaging/build_package.sh" "$VERSION"
fi

# Garde-fous : un paquet PUBLIC ne contient jamais de licence, et c'est bien la bonne version.
python3 - "$ZIP" "$VERSION" <<'PY' || die "Paquet refusé (voir ci-dessus)."
import sys, zipfile
path, version = sys.argv[1:]
with zipfile.ZipFile(path) as z:
    names = z.namelist()
    if any(n.endswith("licence.tiqia") for n in names):
        sys.exit("Ce zip contient une licence : il ne doit jamais être publié (paquet d'un client).")
    root = f"tiqia-glpi-{version}/"
    if z.read(root + "VERSION").decode().strip() != version:
        sys.exit("Le fichier VERSION du paquet ne correspond pas.")
    if root + "install.sh" not in names:
        sys.exit("install.sh absent du paquet.")
PY
SHA="$(sha256sum "$ZIP" | cut -d' ' -f1)"
SIZE="$(stat -c %s "$ZIP")"
ok "Paquet $NAME : $(du -h "$ZIP" | cut -f1), SHA-256 $SHA"

if [ "$FORCE" = 0 ] && s3 s3api head-object --bucket "$TIQIA_BUCKET" --key "$NAME" >/dev/null 2>&1; then
  die "$NAME est déjà publié. Nouvelle version = nouveau numéro (ou --force, déconseillé)."
fi

cp "$ZIP" "$WORK/$NAME"
printf '%s  %s\n' "$SHA" "$NAME" > "$WORK/$NAME.sha256"
python3 - "$VERSION" "$NAME" "$BASE" "$SIZE" "$SHA" > "$WORK/latest.json" <<'PY'
import json, sys
from datetime import datetime, timezone
version, name, base, size, sha = sys.argv[1:]
print(json.dumps({"product": "tiqia-glpi", "version": version, "file": name, "url": f"{base}/{name}",
                  "size": int(size), "sha256": sha,
                  "published_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}, indent=2))
PY

cd "$WORK"
echo "Envoi vers $TIQIA_BUCKET ($ENDPOINT)…"
s3 s3 cp "$NAME" "s3://$TIQIA_BUCKET/$NAME" --acl public-read --only-show-errors \
  --content-type application/zip --cache-control "public, max-age=31536000, immutable"
s3 s3 cp "$NAME.sha256" "s3://$TIQIA_BUCKET/$NAME.sha256" --acl public-read --only-show-errors \
  --content-type "text/plain; charset=utf-8" --cache-control "public, max-age=31536000, immutable"
# latest.json en dernier : la page n'annonce la version qu'une fois le zip en ligne.
s3 s3 cp latest.json "s3://$TIQIA_BUCKET/latest.json" --acl public-read --only-show-errors \
  --content-type application/json --cache-control "no-cache, max-age=60"
ok "Envoyé"

# Vérification comme un client : téléchargement en ligne de commande, sans navigateur.
mkdir verif && cd verif
curl -fsSL --retry 3 -o latest.json "$BASE/latest.json" || die "latest.json inaccessible à $BASE/latest.json"
python3 -c 'import json,sys; v=json.load(open("latest.json"))["version"]; sys.exit(v != sys.argv[1])' "$VERSION" \
  || die "latest.json en ligne n'annonce pas $VERSION (cache ? réessayez dans une minute)"
curl -fsSLO --retry 3 "$BASE/$NAME" || die "Téléchargement impossible : $BASE/$NAME"
curl -fsSLO --retry 3 "$BASE/$NAME.sha256" || die "Empreinte inaccessible : $BASE/$NAME.sha256"
sha256sum -c --quiet "$NAME.sha256" || die "Le fichier téléchargé ne correspond pas à l'empreinte."
ok "Vérifié en ligne de commande : curl -fLO $BASE/$NAME (empreinte conforme)"
echo
echo "La page tiqia.fr/telecharger annonce désormais la version $VERSION (lue dans latest.json)."
echo "Livrer une licence : connectors/glpi/packaging/livrer.sh --client \"…\" --email …"
