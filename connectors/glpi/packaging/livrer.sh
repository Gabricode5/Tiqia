#!/usr/bin/env bash
# Livre une commande Tiqia pour GLPI (côté ÉDITEUR), en une commande, après un paiement Stripe.
#
#   connectors/glpi/packaging/livrer.sh --client "ACME SAS" --email it@acme.fr
#   connectors/glpi/packaging/livrer.sh --client "ACME SAS" --email it@acme.fr --formule hebergee
#
# Options : --formule on-premise|hebergee (défaut on-premise), --duree-jours N (défaut 365),
#           --expire AAAA-MM-JJ (au lieu de --duree-jours, ex. renouvellement : ancienne date + 1 an),
#           --licence-seule (renouvellement : pas de zip, le client importe le .tiqia dans ses réglages),
#           --version X.Y.Z (défaut 1.0.0), --cle chemin (défaut ~/.config/tiqia/licence-signing-key.pem)
#
# Produit dans dist/clients/ :
#   tiqia-glpi-<version>-<client>.zip   logiciel + licence, à envoyer au client (on-premise)
#   <client>-<date>.tiqia               copie de la licence (renouvellement, support)
#   <client>-<date>-email.txt           e-mail prêt à copier-coller
#   registre.csv                        une ligne par licence émise (date d'expiration -> relances)
# Le paquet générique dist/tiqia-glpi-<version>.zip est construit une seule fois (plusieurs
# minutes) puis réutilisé : chaque livraison suivante prend quelques secondes.
set -euo pipefail

CLIENT="" EMAIL="" FORMULE="on-premise" DUREE=365 EXPIRE="" SEULE=0 VERSION="1.0.0"
KEY="$HOME/.config/tiqia/licence-signing-key.pem"
while [ $# -gt 0 ]; do
  case "$1" in
    --client) CLIENT="${2:?}"; shift 2 ;;
    --email) EMAIL="${2:?}"; shift 2 ;;
    --formule) FORMULE="${2:?}"; shift 2 ;;
    --duree-jours) DUREE="${2:?}"; shift 2 ;;
    --expire) EXPIRE="${2:?}"; shift 2 ;;
    --licence-seule) SEULE=1; shift ;;
    --version) VERSION="${2:?}"; shift 2 ;;
    --cle) KEY="${2:?}"; shift 2 ;;
    -h|--help) sed -n '2,19p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Option inconnue : $1 (voir --help)" >&2; exit 2 ;;
  esac
done
die() { printf '✘ %s\n' "$*" >&2; exit 1; }
[ -n "$CLIENT" ] || die "--client est obligatoire (nom de la société, tel qu'il apparaîtra dans la licence)."
[[ "$EMAIL" =~ ^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$ ]] || die "--email invalide : $EMAIL"
[[ "$FORMULE" =~ ^(on-premise|hebergee)$ ]] || die "--formule : on-premise ou hebergee"
[[ "$DUREE" =~ ^[0-9]+$ ]] && [ "$DUREE" -ge 1 ] || die "--duree-jours : nombre de jours"
[ -z "$EXPIRE" ] || [[ "$EXPIRE" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || die "--expire : AAAA-MM-JJ"
[ -r "$KEY" ] || die "Clé de signature introuvable : $KEY"

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
DIST="$ROOT/dist"
OUT="$DIST/clients"
GENERIC="$DIST/tiqia-glpi-$VERSION.zip"
IMAGE="tiqia-glpi-gateway:$VERSION"
mkdir -p "$OUT"
chmod 700 "$OUT"   # contient les e-mails des clients et leurs licences

PAQUET=0
[ "$FORMULE" = on-premise ] && [ "$SEULE" = 0 ] && PAQUET=1
if [ "$PAQUET" = 1 ] && [ ! -f "$GENERIC" ]; then
  echo "Paquet générique $VERSION absent : construction (une seule fois, plusieurs minutes)"
  "$ROOT/connectors/glpi/packaging/build_package.sh" "$VERSION"
fi
if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  echo "Image $IMAGE absente : construction"
  docker build -q -t "$IMAGE" -f "$ROOT/connectors/glpi/Dockerfile" "$ROOT" >/dev/null
fi

slug="$(python3 -c '
import re, sys, unicodedata
s = unicodedata.normalize("NFKD", sys.argv[1]).encode("ascii", "ignore").decode()
print(re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower() or "client")' "$CLIENT")"
today="$(date +%F)"
LICENCE="$OUT/$slug-$today.tiqia"

if [ -n "$EXPIRE" ]; then VALIDITE="--expire $EXPIRE"; else VALIDITE="--duree-jours $DUREE"; fi
# Signature dans l'image livrée : même code de vérification que chez le client.
# --user : pour lire la clé (600, à vous) ; TIQIA_CONFIG_PATH : la config de l'image n'est
# lisible que par l'utilisateur « app », et l'outil n'en a pas besoin.
docker run --rm --user "$(id -u):$(id -g)" -e TIQIA_CONFIG_PATH=/tmp/tiqia.json --entrypoint sh \
  -v "$(readlink -f "$KEY")":/cle.pem:ro "$IMAGE" -c \
  'python -m glpi_connector.licence_admin emettre --key /cle.pem --client "$1" --email "$2" \
     --formule "$3" $4 --sortie /tmp/licence.tiqia >&2 && cat /tmp/licence.tiqia' \
  sh "$CLIENT" "$EMAIL" "$FORMULE" "$VALIDITE" > "$LICENCE.tmp" \
  || { rm -f "$LICENCE.tmp"; die "Échec de l'émission de la licence (voir ci-dessus)."; }
mv "$LICENCE.tmp" "$LICENCE"
chmod 600 "$LICENCE"

read -r licence_id expires < <(python3 - "$LICENCE" <<'PY'
import base64, json, sys
body = open(sys.argv[1], encoding="utf-8").read().strip().splitlines()[1].split(".")[0]
p = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
print(p["id"], p["expires_on"])
PY
)

[ -f "$OUT/registre.csv" ] || echo "date;client;email;formule;expire_le;licence_id;fichier" > "$OUT/registre.csv"
printf '%s;"%s";%s;%s;%s;%s;%s\n' "$today" "${CLIENT//\"/\"\"}" "$EMAIL" "$FORMULE" "$expires" \
  "$licence_id" "$(basename "$LICENCE")" >> "$OUT/registre.csv"

expires_fr="$(date -d "$expires" +%d/%m/%Y)"
MAIL="$OUT/$slug-$today-email.txt"
if [ "$SEULE" = 1 ]; then
  cat > "$MAIL" <<EOF
Objet : Renouvellement de votre licence Tiqia pour GLPI

Bonjour,

Merci pour votre renouvellement. Votre nouvelle licence, valable jusqu'au $expires_fr, est
jointe à cet e-mail (fichier $(basename "$LICENCE")).

Pour l'installer : ouvrez la page des réglages de Tiqia (http://votre-serveur:8000/reglages),
rubrique « Licence », et importez ce fichier. Aucune réinstallation n'est nécessaire.

L'équipe Tiqia
EOF
  echo
  echo "Renouvellement : joignez le fichier .tiqia à l'e-mail."
elif [ "$PAQUET" = 1 ]; then
  ZIP="$OUT/tiqia-glpi-$VERSION-$slug.zip"
  python3 - "$GENERIC" "$ZIP" "$LICENCE" "tiqia-glpi-$VERSION/licence.tiqia" <<'PY'
import shutil, sys, zipfile
src, dst, licence, arcname = sys.argv[1:]
shutil.copyfile(src, dst)
with zipfile.ZipFile(dst, "a") as z:
    if arcname in z.namelist():
        sys.exit("Le paquet générique contient déjà une licence : reconstruisez-le sans --licence.")
    z.write(licence, arcname)
PY
  cat > "$MAIL" <<EOF
Objet : Votre logiciel Tiqia pour GLPI

Bonjour,

Merci pour votre commande. Voici Tiqia pour GLPI (version $VERSION) et votre licence,
valable jusqu'au $expires_fr :

    [LIEN DE TÉLÉCHARGEMENT]

Installation, sur un serveur Linux avec Docker :

    unzip tiqia-glpi-$VERSION-$slug.zip
    cd tiqia-glpi-$VERSION
    ./install.sh

Ouvrez ensuite l'adresse affichée dans le terminal et suivez les étapes : licence, emplacement
des données, mot de passe, base de données, votre GLPI, l'IA, puis votre documentation.
Le guide complet est dans le fichier LISEZMOI.md du dossier.

Avant de commencer, préparez l'App-Token et le jeton d'API de votre GLPI (API REST activée).

Une question ? Répondez simplement à cet e-mail.

L'équipe Tiqia
EOF
  echo
  echo "✔ Paquet  : $ZIP ($(du -h "$ZIP" | cut -f1))"
else
  cat > "$MAIL" <<EOF
Objet : Mise en service de votre Tiqia pour GLPI

Bonjour,

Merci pour votre commande. Votre licence Tiqia pour GLPI (formule hébergée) est valable
jusqu'au $expires_fr.

Pour mettre votre instance en service, nous avons besoin de :
  - l'adresse de votre GLPI, joignable depuis Internet (API REST activée) ;
  - un App-Token et le jeton d'API d'un compte GLPI dédié à Tiqia ;
  - un créneau de 30 minutes pour vérifier ensemble les premières suggestions.

Répondez simplement à cet e-mail.

L'équipe Tiqia
EOF
  echo
  echo "Formule hébergée : pas de paquet. Importez la licence dans les réglages de son instance."
fi
echo "✔ Licence : $LICENCE (expire le $expires_fr)"
echo "✔ E-mail  : $MAIL   -> à envoyer à $EMAIL"
echo "  Registre : $OUT/registre.csv"
