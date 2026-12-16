FROM python:3.11-slim

WORKDIR /app

# Dépendances système pour Postgres
RUN apt-get update && apt-get install -y libpq-dev gcc && rm -rf /var/lib/apt/lists/*

# Installation des dépendances Python
COPY pyproject.toml .
RUN pip install --no-cache-dir .

COPY . .

# Exécution en utilisateur non-root (audit sécurité 2026-08-25) : python:3.11-slim, contrairement
# aux images node:*-slim, ne fournit aucun utilisateur applicatif par défaut. chown -R sur /app
# ENTIER (pas seulement le code) car aucun autre chemin n'est écrit au runtime ici (pas de
# fichiers locaux — migrations et logs passent par Postgres/stdout, cf. absence de FileHandler).
RUN groupadd --system appuser \
    && useradd --system --gid appuser --home-dir /app --shell /usr/sbin/nologin appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000


# --proxy-headers : garde X-Forwarded-Proto (schéma https derrière Render). ATTENTION :
# avec --forwarded-allow-ips='*', request.client prend l'IP la plus à GAUCHE de
# X-Forwarded-For, que le client peut forger (Render ajoute à droite sans nettoyer). Le
# rate limiting n'utilise donc PAS request.client mais dependencies.get_client_ip
# (audit sécurité 2026-12-05) — ne jamais s'appuyer sur request.client.host ailleurs.
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
