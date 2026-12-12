#!/usr/bin/env bash
# Fabrique le paquet téléchargeable de Tiqia on-premise (côté ÉDITEUR).
#
#   connectors/glpi/packaging/build_package.sh 1.0.0
#       -> dist/tiqia-glpi-1.0.0.zip            paquet générique (sans licence)
#   connectors/glpi/packaging/build_package.sh 1.0.0 --licence chemin/licence.tiqia
#       -> dist/tiqia-glpi-1.0.0-<client>.zip   paquet prêt pour un client
#
# Contenu du zip (aucun code source) :
#   tiqia-glpi-<version>/
#     install.sh            seule commande à lancer chez le client
#     docker-compose.yml    sans section build : utilise les images fournies
#     images/*.tar.gz       logiciel déjà construit + base pgvector (docker save)
#     licence.tiqia         licence du client (si --licence)
#     documentation/        dossier où déposer les procédures
#     LISEZMOI.md, VERSION
set -euo pipefail

VERSION="${1:?Usage : build_package.sh <version> [--licence fichier]}"
shift
LICENCE=""
while [ $# -gt 0 ]; do
  case "$1" in
    --licence) LICENCE="${2:?--licence attend un fichier}"; shift 2 ;;
    *) echo "Option inconnue : $1" >&2; exit 2 ;;
  esac
done
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+([-.][A-Za-z0-9]+)?$ ]] || { echo "Version invalide : $VERSION" >&2; exit 2; }

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
DEPLOY="$ROOT/connectors/glpi/deploy"
DIST="$ROOT/dist"
NAME="tiqia-glpi-$VERSION"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
OUT="$WORK/$NAME"
mkdir -p "$OUT/images" "$OUT/documentation" "$DIST"

echo "1/4 Construction de l'image tiqia-glpi-gateway:$VERSION"
docker build -q -t "tiqia-glpi-gateway:$VERSION" -f "$ROOT/connectors/glpi/Dockerfile" "$ROOT" >/dev/null
docker pull -q pgvector/pgvector:pg16 >/dev/null

echo "2/4 Export des images (plusieurs minutes)"
docker save "tiqia-glpi-gateway:$VERSION" | gzip -6 > "$OUT/images/tiqia-glpi-gateway-$VERSION.tar.gz"
docker save pgvector/pgvector:pg16 | gzip -6 > "$OUT/images/pgvector-pg16.tar.gz"

echo "3/4 Assemblage"
cp "$DEPLOY/install.sh" "$OUT/install.sh"
chmod 755 "$OUT/install.sh"
cp "$DEPLOY/README.md" "$OUT/LISEZMOI.md"
printf '%s\n' "$VERSION" > "$OUT/VERSION"
touch "$OUT/documentation/.gitkeep"
# docker-compose sans section build (le client n'a pas les sources).
python3 - "$DEPLOY/docker-compose.yml" "$OUT/docker-compose.yml" <<'PY'
import re, sys
src = open(sys.argv[1], encoding="utf-8").read()
out = re.sub(r"  build:\n    context: [^\n]+\n    dockerfile: [^\n]+\n", "", src, count=1)
assert "build:" not in out, "section build non retirée"
open(sys.argv[2], "w", encoding="utf-8").write(out)
PY

suffix=""
if [ -n "$LICENCE" ]; then
  cp "$LICENCE" "$OUT/licence.tiqia"
  client="$(python3 - "$LICENCE" <<'PY'
import base64, json, re, sys, unicodedata
line = open(sys.argv[1], encoding="utf-8").read().strip().splitlines()[1].split(".")[0]
client = json.loads(base64.urlsafe_b64decode(line + "=" * (-len(line) % 4)))["client"]
slug = unicodedata.normalize("NFKD", client).encode("ascii", "ignore").decode()
print(re.sub(r"[^A-Za-z0-9]+", "-", slug).strip("-").lower() or "client")
PY
)"
  suffix="-$client"
fi

echo "4/4 Archive"
ZIP="$DIST/$NAME$suffix.zip"
rm -f "$ZIP"
(cd "$WORK" && zip -q -r -X "$ZIP" "$NAME")
echo "Paquet : $ZIP ($(du -h "$ZIP" | cut -f1))"
