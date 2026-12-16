# Démo Tiqia sur Jira Service Management

Même logiciel que pour GLPI. Tiqia lit les nouvelles demandes d'un projet Jira Service
Management et dépose une suggestion en **commentaire interne** (visible des agents,
jamais du demandeur), avec le préfixe `[Suggestion IA - à valider]`. L'agent la relit,
l'adapte et répond lui-même. Si la documentation ne couvre pas le sujet, rien n'est
déposé.

Limite connue : seul Jira **Service Management** distingue commentaire interne et réponse
au client. Un projet Jira Software classique n'est pas pris en charge (refusé exprès).

## 1. Créer une instance Jira de test (15 minutes, à faire soi-même)

1. Créer un site gratuit sur https://www.atlassian.com/software/jira/service-management/free
   (jusqu'à 3 agents). Noter l'adresse, par exemple `https://tiqia-demo.atlassian.net`.
2. Créer un projet de service « IT service management », clé par exemple `IT`.
3. Créer un jeton d'API pour le compte qui servira de compte de service :
   https://id.atlassian.com/manage-profile/security/api-tokens
   Ce compte doit être **agent** du projet (sinon le commentaire interne est refusé).

## 2. Brancher Tiqia

Dans le fichier `.env` du dossier d'installation (à côté de `docker-compose.yml`) :

```
JIRA_URL=https://tiqia-demo.atlassian.net
JIRA_DEPLOYMENT=cloud
JIRA_EMAIL=compte.de.service@exemple.fr
JIRA_API_TOKEN=<jeton d'API>
JIRA_PROJECT_KEY=IT
```

Jira Data Center : `JIRA_DEPLOYMENT=datacenter`, `JIRA_API_TOKEN` = jeton d'accès
personnel, `JIRA_EMAIL` inutile. Par défaut, Tiqia regarde les demandes du projet dont le
statut est dans la catégorie « À faire » ; `JIRA_JQL` remplace cette requête si besoin.

Reconstruire l'image puis tester la connexion (n'écrit rien dans Jira) :

```
docker compose build
docker compose --profile jira run --rm gateway-jira python -m glpi_connector.jira_worker --check
```

## 3. Créer les demandes de démonstration

```
docker compose --profile jira run --rm gateway-jira python -m glpi_connector.scripts.jira_demo_seed --list
```

Reprendre l'id du centre de services et celui d'un type de demande (« Get IT help »), puis :

```
docker compose --profile jira run --rm -v ./jira-demo:/demo:ro gateway-jira \
  python -m glpi_connector.scripts.jira_demo_seed --desk <id> --type <id> --file /demo/demandes_demo.json
```

Le fichier contient 8 demandes : 6 couvertes par la documentation de démonstration, 2
hors sujet (badge parking, chaises) pour montrer que Tiqia se tait.

## 4. Lancer

Un passage, avec bilan (pratique pendant une démo) :

```
docker compose --profile jira run --rm gateway-jira python -m glpi_connector.jira_worker --once
```

En continu (toutes les 60 secondes) :

```
docker compose --profile jira up -d gateway-jira
```

Le mode à blanc, la licence et la clé IA sont ceux réglés dans `/reglages`. En mode à
blanc, rien n'est écrit dans Jira : les suggestions apparaissent seulement dans les
journaux (`docker compose logs gateway-jira`).

## Ce que la démo ne fait pas encore

- Pas d'écran Jira dans l'assistant d'installation ni dans `/reglages` (variables `.env`).
- Les demandes Jira hors documentation ne remontent pas encore dans la liste « sujets à
  documenter » de `/reglages`.
- Pas de source citée dans la suggestion (même limite que sur GLPI aujourd'hui).
