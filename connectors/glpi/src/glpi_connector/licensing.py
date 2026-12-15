"""Licence Tiqia : fichier signé, vérifié HORS LIGNE (aucun appel réseau).

Format du fichier `licence.tiqia` (texte) :

    TIQIA-LICENCE-1
    <charge utile JSON en base64url>.<signature Ed25519 en base64url>

La signature est faite avec la clé PRIVÉE du vendeur (jamais livrée, jamais dans ce dépôt) ;
le logiciel ne contient que la clé PUBLIQUE ci-dessous. Modifier un seul caractère de la
licence (date, formule, client) invalide la signature.

La clé publique n'est volontairement PAS surchargeable par variable d'environnement : un
client pourrait sinon signer ses propres licences. Les tests la remplacent par monkeypatch.

Expiration : délai de grâce de GRACE_DAYS jours (bandeau d'avertissement, service
maintenu), puis la passerelle cesse de traiter les tickets.
"""
from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field
from datetime import date, timedelta

HEADER = "TIQIA-LICENCE-1"
PRODUCT = "tiqia-glpi"
GRACE_DAYS = 15
FORMULES = {
    "on-premise": "Hébergée chez vous (on-premise)",
    "hebergee": "Hébergée par Tiqia",
    "essai": "Essai (hébergée chez vous)",   # émise à la main, 14 jours par défaut (livrer.sh --essai)
}

# Clé publique Ed25519 du vendeur (32 octets, base64). La clé privée correspondante est
# conservée hors du dépôt par l'éditeur (cf. glpi_connector.licence_admin).
PUBLIC_KEY_B64 = "/Xvy96U25S36z6nZPm3viC10YcAMiqtw+qCYki72MGY="


class LicenceError(ValueError):
    """Licence absente, illisible, falsifiée ou destinée à un autre produit."""


@dataclass(frozen=True)
class Licence:
    licence_id: str
    client: str
    email: str
    formule: str
    issued_on: date
    expires_on: date
    limits: dict = field(default_factory=dict)

    @property
    def formule_label(self) -> str:
        return FORMULES.get(self.formule, self.formule)

    def state(self, today: date | None = None) -> str:
        """"valid" | "grace" (expirée depuis moins de GRACE_DAYS jours) | "expired"."""
        today = today or date.today()
        if today <= self.expires_on:
            return "valid"
        if today <= self.expires_on + timedelta(days=GRACE_DAYS):
            return "grace"
        return "expired"

    def usable(self, today: date | None = None) -> bool:
        return self.state(today) in ("valid", "grace")

    def days_left(self, today: date | None = None) -> int:
        return (self.expires_on - (today or date.today())).days


def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _b64d(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _public_key():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    return Ed25519PublicKey.from_public_bytes(base64.b64decode(PUBLIC_KEY_B64))


def sign_licence(payload: dict, private_key) -> str:
    """Côté VENDEUR uniquement (outil licence_admin, boutique) : produit le texte du fichier."""
    body = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    return f"{HEADER}\n{_b64e(body)}.{_b64e(private_key.sign(body))}\n"


def verify_licence(text: str) -> Licence:
    """Vérifie signature et contenu. Lève LicenceError avec un message lisible sinon."""
    from cryptography.exceptions import InvalidSignature

    lines = [line.strip() for line in (text or "").strip().splitlines() if line.strip()]
    # Collée depuis un e-mail, la longue ligne signée peut arriver coupée en plusieurs
    # morceaux (ou avec des espaces) : base64url n'en contient jamais, on les retire.
    signed = "".join("".join(line.split()) for line in lines[1:])
    if not lines or lines[0] != HEADER or signed.count(".") != 1:
        raise LicenceError("Ce fichier n'est pas une licence Tiqia.")
    body_b64, sig_b64 = signed.split(".", 1)
    try:
        body, signature = _b64d(body_b64), _b64d(sig_b64)
    except (ValueError, TypeError):
        raise LicenceError("Licence illisible (fichier tronqué ou modifié).") from None
    try:
        _public_key().verify(signature, body)
    except (InvalidSignature, ValueError):
        raise LicenceError("Signature invalide : licence modifiée ou non émise par Tiqia.") from None
    try:
        data = json.loads(body)
        if data.get("product") != PRODUCT:
            raise LicenceError("Cette licence concerne un autre produit.")
        return Licence(
            licence_id=str(data["id"]), client=str(data["client"]), email=str(data.get("email", "")),
            formule=str(data["formule"]), issued_on=date.fromisoformat(data["issued_on"]),
            expires_on=date.fromisoformat(data["expires_on"]), limits=dict(data.get("limits") or {}),
        )
    except (KeyError, ValueError, TypeError) as exc:
        if isinstance(exc, LicenceError):
            raise
        raise LicenceError("Contenu de licence incomplet.") from None


def current_licence(data: dict | None = None) -> Licence | None:
    """Licence enregistrée (fichier de configuration), ou None si absente / invalide."""
    from glpi_connector import runtime_config
    text = (data if data is not None else runtime_config.load()).get("licence")
    if not text:
        return None
    try:
        return verify_licence(text)
    except LicenceError:
        return None


def licence_problem(data: dict | None = None, today: date | None = None) -> str | None:
    """Raison pour laquelle la passerelle ne doit PAS traiter de tickets, ou None."""
    lic = current_licence(data)
    if lic is None:
        return "Aucune licence valide : importez votre fichier licence.tiqia dans les réglages."
    if not lic.usable(today):
        return f"Licence expirée le {lic.expires_on:%d/%m/%Y} : renouvelez votre abonnement."
    return None
