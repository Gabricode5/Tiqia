"""Authentification de la page de réglages (réseau interne du client).

- Mot de passe admin choisi dans l'assistant d'installation, stocké HACHÉ (scrypt, stdlib)
  dans le fichier de configuration (cf. runtime_config). Format :
  scrypt:n:r:p:sel_hex:hash_hex (sans "$", pour rester utilisable dans un .env).
- Session : cookie signé HMAC-SHA256 avec GATEWAY_ADMIN_KEY, durée limitée, HttpOnly,
  SameSite=Strict (le navigateur ne l'envoie jamais depuis un autre site : protège les
  formulaires contre le CSRF, en plus du contrôle d'Origin dans glpi_connector.web).
- Limitation des essais de mot de passe par adresse IP.
"""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from collections import defaultdict, deque

SESSION_COOKIE = "tiqia_session"
SESSION_TTL_SECONDS = 8 * 3600
MIN_PASSWORD_LENGTH = 10

_SCRYPT_N, _SCRYPT_R, _SCRYPT_P = 2**14, 8, 1


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=_SCRYPT_N, r=_SCRYPT_R, p=_SCRYPT_P)
    return f"scrypt:{_SCRYPT_N}:{_SCRYPT_R}:{_SCRYPT_P}:{salt.hex()}:{digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, n, r, p, salt_hex, hash_hex = stored.split(":")
        if algo != "scrypt":
            return False
        digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), n=int(n), r=int(r), p=int(p))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest.hex(), hash_hex)


def _sign(payload: str, secret: str) -> str:
    return hmac.new(secret.encode(), payload.encode(), hashlib.sha256).hexdigest()


def make_session(secret: str, *, now: float | None = None) -> str:
    expires = int((now or time.time()) + SESSION_TTL_SECONDS)
    nonce = secrets.token_hex(8)
    payload = f"{expires}.{nonce}"
    return f"{payload}.{_sign(payload, secret)}"


def check_session(token: str | None, secret: str, *, now: float | None = None) -> bool:
    if not token or not secret:
        return False
    try:
        expires, nonce, signature = token.split(".")
    except ValueError:
        return False
    if not hmac.compare_digest(signature, _sign(f"{expires}.{nonce}", secret)):
        return False
    return expires.isdigit() and int(expires) > (now or time.time())


class LoginThrottle:
    """Au plus `max_failures` échecs par IP sur une fenêtre glissante."""

    def __init__(self, max_failures: int = 5, window_seconds: int = 600):
        self.max_failures = max_failures
        self.window = window_seconds
        self._failures: dict[str, deque] = defaultdict(deque)

    def _prune(self, ip: str, now: float) -> deque:
        q = self._failures[ip]
        while q and q[0] < now - self.window:
            q.popleft()
        return q

    def blocked(self, ip: str, *, now: float | None = None) -> bool:
        return len(self._prune(ip, now or time.time())) >= self.max_failures

    def failure(self, ip: str, *, now: float | None = None) -> None:
        now = now or time.time()
        self._prune(ip, now).append(now)

    def success(self, ip: str) -> None:
        self._failures.pop(ip, None)
