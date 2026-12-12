"""Outil ÉDITEUR des licences Tiqia (jamais utilisé chez le client).

    python -m glpi_connector.licence_admin keygen  --key ~/.config/tiqia/licence-signing-key.pem
    python -m glpi_connector.licence_admin emettre --key ... --client "ACME SAS" \\
        --email it@acme.fr --formule on-premise --duree-jours 365 --sortie licence.tiqia
    python -m glpi_connector.licence_admin verifier licence.tiqia

La clé privée signe les licences : à garder hors du dépôt, sauvegardée (sa perte empêche
d'émettre des licences acceptées par les logiciels déjà livrés), jamais transmise.
"""
from __future__ import annotations

import argparse
import base64
import os
import sys
import uuid
from datetime import date, timedelta
from pathlib import Path

from glpi_connector import licensing


def load_private_key(path: Path):
    from cryptography.hazmat.primitives.serialization import load_pem_private_key
    return load_pem_private_key(path.read_bytes(), password=None)


def build_payload(*, client: str, email: str, formule: str, expires_on: date, limits: dict | None = None,
                  issued_on: date | None = None, licence_id: str | None = None) -> dict:
    if formule not in licensing.FORMULES:
        raise ValueError(f"Formule inconnue : {formule} (attendu : {', '.join(licensing.FORMULES)})")
    return {
        "id": licence_id or str(uuid.uuid4()),
        "product": licensing.PRODUCT,
        "client": client,
        "email": email,
        "formule": formule,
        "issued_on": (issued_on or date.today()).isoformat(),
        "expires_on": expires_on.isoformat(),
        "limits": limits or {},
    }


def cmd_keygen(args) -> int:
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    path = Path(args.key).expanduser()
    if path.exists():
        print(f"{path} existe déjà : refus d'écraser une clé de signature.", file=sys.stderr)
        return 1
    key = Ed25519PrivateKey.generate()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                   serialization.NoEncryption()))
    public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    print(f"Clé privée écrite dans {path} (à sauvegarder, ne jamais partager).")
    print(f"Clé publique à placer dans licensing.PUBLIC_KEY_B64 : {base64.b64encode(public).decode()}")
    return 0


def cmd_issue(args) -> int:
    expires = date.fromisoformat(args.expire) if args.expire else date.today() + timedelta(days=args.duree_jours)
    payload = build_payload(client=args.client, email=args.email, formule=args.formule, expires_on=expires)
    text = licensing.sign_licence(payload, load_private_key(Path(args.key).expanduser()))
    licensing.verify_licence(text)   # garde-fou : la clé privée correspond bien à la clé publique livrée
    Path(args.sortie).write_text(text, encoding="utf-8")
    print(f"Licence {payload['id']} : {args.client}, {args.formule}, valable jusqu'au {expires:%d/%m/%Y} -> {args.sortie}")
    return 0


def cmd_verify(args) -> int:
    try:
        lic = licensing.verify_licence(Path(args.fichier).read_text(encoding="utf-8"))
    except licensing.LicenceError as exc:
        print(f"INVALIDE : {exc}")
        return 1
    print(f"VALIDE ({lic.state()}) : {lic.client} <{lic.email}>, {lic.formule_label}, "
          f"émise le {lic.issued_on:%d/%m/%Y}, expire le {lic.expires_on:%d/%m/%Y}, id {lic.licence_id}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("keygen", help="créer la paire de clés de signature")
    k.add_argument("--key", required=True)
    k.set_defaults(func=cmd_keygen)
    i = sub.add_parser("emettre", help="émettre une licence")
    i.add_argument("--key", required=True)
    i.add_argument("--client", required=True)
    i.add_argument("--email", required=True)
    i.add_argument("--formule", required=True, choices=sorted(licensing.FORMULES))
    g = i.add_mutually_exclusive_group(required=True)
    g.add_argument("--duree-jours", type=int)
    g.add_argument("--expire", help="AAAA-MM-JJ")
    i.add_argument("--sortie", default="licence.tiqia")
    i.set_defaults(func=cmd_issue)
    v = sub.add_parser("verifier", help="vérifier un fichier licence")
    v.add_argument("fichier")
    v.set_defaults(func=cmd_verify)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
