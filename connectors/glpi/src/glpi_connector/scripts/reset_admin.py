"""Redéfinit le mot de passe administrateur des pages web (mot de passe oublié).

    printf '%s' "$nouveau_mdp" | python -m glpi_connector.scripts.reset_admin
Lancé par : ./install.sh --reinitialiser-admin
"""
import sys

from glpi_connector import runtime_config
from glpi_connector.web_auth import MIN_PASSWORD_LENGTH, hash_password


def main() -> int:
    password = sys.stdin.read().rstrip("\n")
    if len(password) < MIN_PASSWORD_LENGTH:
        print(f"Mot de passe trop court ({MIN_PASSWORD_LENGTH} caractères minimum).", file=sys.stderr)
        return 1
    runtime_config.update(admin_password_hash=hash_password(password))
    print("Mot de passe administrateur mis à jour.")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
