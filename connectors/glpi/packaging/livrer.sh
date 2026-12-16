#!/usr/bin/env bash
# Livre une commande Tiqia pour GLPI (côté ÉDITEUR), en une commande, après un paiement Stripe.
#
#   connectors/glpi/packaging/livrer.sh --client "ACME SAS" --email it@acme.fr
#   connectors/glpi/packaging/livrer.sh --client "ACME SAS" --email it@acme.fr --formule hebergee
#   connectors/glpi/packaging/livrer.sh --client "ACME SAS" --email it@acme.fr --essai
#
# Le logiciel se télécharge sur tiqia.fr/telecharger (publier.sh) : seule la LICENCE est propre
# au client. Elle part par e-mail, en texte et en pièce jointe, avec la commande d'installation.
#
# Options : --formule on-premise|hebergee (défaut on-premise),
#           --essai (licence d'essai, 14 jours par défaut, envoyée à la main),
#           --duree-jours N (défaut 365), --expire AAAA-MM-JJ (ex. renouvellement : ancienne date + 1 an),
#           --licence-seule (renouvellement : e-mail « importez la licence dans vos réglages »),
#           --avec-zip (ancienne livraison : zip avec licence intégrée, client sans accès Internet),
#           --version X.Y.Z (défaut : connectors/glpi/VERSION), --cle chemin (défaut
#           ~/.config/tiqia/licence-signing-key.pem), --config fichier (défaut
#           ~/.config/tiqia/telechargement.env, pour l'adresse de téléchargement).
#
# Produit dans dist/clients/ :
#   <client>-<date>.tiqia       la licence (pièce jointe, renouvellement, support)
#   <client>-<date>.eml         l'e-mail prêt à envoyer, licence jointe (s'ouvre dans Thunderbird,
#                               Outlook, Apple Mail : vérifier, puis Envoyer)
#   <client>-<date>-email.txt   le même texte, à copier-coller (Gmail web : joindre le .tiqia)
#   registre.csv                une ligne par licence émise (date d'expiration -> relances)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
CLIENT="" EMAIL="" FORMULE="on-premise" DUREE="" EXPIRE="" SEULE=0 ZIPMODE=0 ESSAI=0
VERSION="$(cat "$ROOT/connectors/glpi/VERSION")"
KEY="$HOME/.config/tiqia/licence-signing-key.pem"
CONFIG="$HOME/.config/tiqia/telechargement.env"
while [ $# -gt 0 ]; do
  case "$1" in
    --client) CLIENT="${2:?}"; shift 2 ;;
    --email) EMAIL="${2:?}"; shift 2 ;;
    --formule) FORMULE="${2:?}"; shift 2 ;;
    --essai) ESSAI=1; shift ;;
    --duree-jours) DUREE="${2:?}"; shift 2 ;;
    --expire) EXPIRE="${2:?}"; shift 2 ;;
    --licence-seule) SEULE=1; shift ;;
    --avec-zip) ZIPMODE=1; shift ;;
    --version) VERSION="${2:?}"; shift 2 ;;
    --cle) KEY="${2:?}"; shift 2 ;;
    --config) CONFIG="${2:?}"; shift 2 ;;
    -h|--help) sed -n '2,25p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Option inconnue : $1 (voir --help)" >&2; exit 2 ;;
  esac
done
die() { printf '✘ %s\n' "$*" >&2; exit 1; }
warn() { printf '⚠ %s\n' "$*" >&2; }
if [ "$ESSAI" = 1 ]; then
  [ "$FORMULE" = on-premise ] || die "--essai ne concerne que la formule hébergée chez le client."
  FORMULE=essai
  DUREE="${DUREE:-14}"
fi
DUREE="${DUREE:-365}"
[ -n "$CLIENT" ] || die "--client est obligatoire (nom de la société, tel qu'il apparaîtra dans la licence)."
[[ "$EMAIL" =~ ^[^@[:space:]]+@[^@[:space:]]+\.[^@[:space:]]+$ ]] || die "--email invalide : $EMAIL"
[[ "$FORMULE" =~ ^(on-premise|hebergee|essai)$ ]] || die "--formule : on-premise ou hebergee"
[[ "$DUREE" =~ ^[0-9]+$ ]] && [ "$DUREE" -ge 1 ] || die "--duree-jours : nombre de jours"
[ -z "$EXPIRE" ] || [[ "$EXPIRE" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || die "--expire : AAAA-MM-JJ"
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "--version invalide : $VERSION"
[ -r "$KEY" ] || die "Clé de signature introuvable : $KEY"
[ "$ZIPMODE" = 0 ] || [ "$FORMULE" != hebergee ] || die "--avec-zip n'a pas de sens pour la formule hébergée."

# Adresse publique des téléchargements (seule valeur lue dans la configuration Scaleway).
BASE="${TIQIA_DOWNLOAD_BASE_URL:-}"
if [ -z "$BASE" ] && [ -r "$CONFIG" ]; then
  BASE="$(sed -n 's/^TIQIA_DOWNLOAD_BASE_URL=//p' "$CONFIG" | tail -1 | tr -d '"'"'"' ')"
fi
BASE="${BASE:-https://telechargement.tiqia.fr}"
BASE="${BASE%/}"

DIST="$ROOT/dist"
OUT="$DIST/clients"
IMAGE="tiqia-glpi-gateway:$VERSION"
mkdir -p "$OUT"
chmod 700 "$OUT"   # contient les e-mails des clients et leurs licences

# Le client télécharge-t-il bien cette version ? On récupère l'empreinte publiée (aussi
# donnée dans l'e-mail). Absente : on prévient, sans bloquer (publication à faire avant l'envoi).
SHA=""
if [ "$FORMULE" != hebergee ] && [ "$SEULE" = 0 ] && [ "$ZIPMODE" = 0 ]; then
  if SHA="$(curl -fsS --max-time 10 "$BASE/tiqia-glpi-$VERSION.zip.sha256" 2>/dev/null | cut -d' ' -f1)" && [ -n "$SHA" ]; then
    echo "Version $VERSION publiée : $BASE/tiqia-glpi-$VERSION.zip"
  else
    SHA=""
    warn "tiqia-glpi-$VERSION.zip n'est pas (encore) en ligne à $BASE : lancez publier.sh avant d'envoyer l'e-mail."
  fi
fi

if [ "$ZIPMODE" = 1 ] && [ ! -f "$DIST/tiqia-glpi-$VERSION.zip" ]; then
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
STEM="$OUT/$slug-$today"
# Deux licences le même jour pour le même client (vente puis correction…) : on n'écrase rien.
[ ! -e "$STEM.tiqia" ] || STEM="$STEM-$(date +%H%M%S)"
LICENCE="$STEM.tiqia"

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
lines = open(sys.argv[1], encoding="utf-8").read().strip().splitlines()
body = lines[1].split(".")[0]
p = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
print(p["id"], p["expires_on"])
PY
)

[ -f "$OUT/registre.csv" ] || echo "date;client;email;formule;expire_le;licence_id;fichier" > "$OUT/registre.csv"
printf '%s;"%s";%s;%s;%s;%s;%s\n' "$today" "${CLIENT//\"/\"\"}" "$EMAIL" "$FORMULE" "$expires" \
  "$licence_id" "$(basename "$LICENCE")" >> "$OUT/registre.csv"

if [ "$ZIPMODE" = 1 ]; then
  ZIP="$OUT/tiqia-glpi-$VERSION-$slug.zip"
  python3 - "$DIST/tiqia-glpi-$VERSION.zip" "$ZIP" "$LICENCE" "tiqia-glpi-$VERSION/licence.tiqia" <<'PY'
import shutil, sys, zipfile
src, dst, licence, arcname = sys.argv[1:]
shutil.copyfile(src, dst)
with zipfile.ZipFile(dst, "a") as z:
    if arcname in z.namelist():
        sys.exit("Le paquet générique contient déjà une licence : reconstruisez-le sans --licence.")
    z.write(licence, arcname)
PY
fi

if [ "$SEULE" = 1 ]; then KIND=renouvellement
elif [ "$FORMULE" = hebergee ]; then KIND=hebergee
elif [ "$ZIPMODE" = 1 ]; then KIND=zip
else KIND=telechargement; fi

# E-mail : texte à copier-coller + message .eml prêt à envoyer, licence jointe.
python3 - "$KIND" "$FORMULE" "$CLIENT" "$EMAIL" "$VERSION" "$BASE" "$SHA" "$expires" "$LICENCE" \
  "$STEM" "${TIQIA_FROM:-Tiqia <contact@tiqia.fr>}" <<'PY'
import sys
from datetime import date
from email.message import EmailMessage
from email.policy import SMTP
from email.utils import formatdate, make_msgid

kind, formule, client, to, version, base, sha, expires, licence_path, stem, sender = sys.argv[1:]
licence = open(licence_path, encoding="utf-8").read().strip()
until = date.fromisoformat(expires).strftime("%d/%m/%Y")
name = f"tiqia-glpi-{version}"
one_liner = f"curl -fLO {base}/{name}.zip && unzip {name}.zip && cd {name} && ./install.sh"
licence_block = "\n".join("    " + line for line in licence.splitlines())
essai = formule == "essai"

if kind == "telechargement":
    subject = ("Votre essai de Tiqia pour GLPI" if essai else "Votre licence Tiqia pour GLPI")
    intro = (f"Voici votre licence d'essai de Tiqia pour GLPI, valable jusqu'au {until}."
             if essai else f"Merci pour votre commande. Votre licence Tiqia pour GLPI est valable jusqu'au {until}.")
    integrity = (f"\nEmpreinte SHA-256 du fichier (facultatif) :\n    {sha}  {name}.zip\n" if sha else "")
    body = f"""Bonjour,

{intro}

1. Sur votre serveur Linux (Docker requis), téléchargez et lancez l'installation :

    {one_liner}

   Le logiciel est aussi téléchargeable sur https://tiqia.fr/telecharger
{integrity}
2. Ouvrez l'adresse affichée dans le terminal. À la première étape, collez votre licence :

{licence_block}

   Elle est aussi jointe à cet e-mail (licence.tiqia) : déposé dans le dossier {name}
   avant ./install.sh, le fichier est détecté tout seul.

3. Suivez les étapes suivantes dans le navigateur : emplacement des données, mot de passe,
   base de données, votre GLPI, l'IA, puis votre documentation. Tiqia démarre en mode à
   blanc : rien n'est écrit dans GLPI tant que vous ne l'activez pas.

Avant de commencer, préparez l'App-Token et le jeton d'API de votre GLPI (API REST activée).
Le guide complet est dans le fichier LISEZMOI.md du dossier.

Une question ? Répondez simplement à cet e-mail.

L'équipe Tiqia
"""
elif kind == "renouvellement":
    subject = "Renouvellement de votre licence Tiqia pour GLPI"
    body = f"""Bonjour,

Merci pour votre renouvellement. Votre nouvelle licence est valable jusqu'au {until}.

Pour l'installer : ouvrez la page des réglages de Tiqia (http://votre-serveur:8000/reglages),
rubrique « Licence », et collez-y le texte ci-dessous (ou le contenu du fichier joint
licence.tiqia). Aucune réinstallation n'est nécessaire.

{licence_block}

L'équipe Tiqia
"""
elif kind == "zip":
    subject = "Votre logiciel Tiqia pour GLPI"
    body = f"""Bonjour,

Merci pour votre commande. Voici Tiqia pour GLPI (version {version}) et votre licence,
valable jusqu'au {until} :

    [LIEN DE TÉLÉCHARGEMENT]

Installation, sur un serveur Linux avec Docker :

    unzip {name}-*.zip
    cd {name}
    ./install.sh

La licence est déjà dans le dossier. Ouvrez l'adresse affichée dans le terminal et suivez les
étapes. Avant de commencer, préparez l'App-Token et le jeton d'API de votre GLPI.

L'équipe Tiqia
"""
else:  # hebergee
    subject = "Mise en service de votre Tiqia pour GLPI"
    body = f"""Bonjour,

Merci pour votre commande. Votre licence Tiqia pour GLPI (formule hébergée) est valable
jusqu'au {until}.

Pour mettre votre instance en service, nous avons besoin de :
  - l'adresse de votre GLPI, joignable depuis Internet (API REST activée) ;
  - un App-Token et le jeton d'API d'un compte GLPI dédié à Tiqia ;
  - un créneau de 30 minutes pour vérifier ensemble les premières suggestions.

Répondez simplement à cet e-mail.

L'équipe Tiqia
"""

with open(stem + "-email.txt", "w", encoding="utf-8") as fh:
    fh.write(f"À : {to}\nObjet : {subject}\n\n{body}")

msg = EmailMessage(policy=SMTP)
msg["From"] = sender
msg["To"] = to
msg["Subject"] = subject
msg["Date"] = formatdate(localtime=True)
msg["Message-ID"] = make_msgid(domain="tiqia.fr")
msg["X-Unsent"] = "1"   # Outlook l'ouvre comme un brouillon à envoyer
msg.set_content(body, cte="quoted-printable")
if kind != "hebergee":
    msg.add_attachment(licence + "\n", subtype="plain", filename="licence.tiqia")
with open(stem + ".eml", "wb") as fh:
    fh.write(msg.as_bytes())
PY
chmod 600 "$STEM.eml" "$STEM-email.txt"

expires_fr="$(date -d "$expires" +%d/%m/%Y)"
echo
[ "$ZIPMODE" = 1 ] && echo "✔ Paquet  : $ZIP ($(du -h "$ZIP" | cut -f1)) -> à déposer sur un partage, lien dans l'e-mail"
echo "✔ Licence : $LICENCE ($FORMULE, expire le $expires_fr)"
echo "✔ E-mail  : $STEM.eml   -> à ouvrir, vérifier et envoyer à $EMAIL"
echo "            ($STEM-email.txt : même texte à copier-coller, joindre le .tiqia)"
echo "  Registre : $OUT/registre.csv"
