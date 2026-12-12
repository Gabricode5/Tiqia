# Passerelle Tiqia pour GLPI : installation

Une commande installe et démarre tout : la base vectorielle, l'indexation de votre
documentation, l'API de contrôle et le service qui relève les tickets GLPI.

## Avant de commencer

- Un serveur Linux avec **Docker** et le plugin **docker compose**, plus `curl`.
- **GLPI 10** joignable depuis ce serveur, avec l'API REST activée :
  *Configuration > Générale > API* : activer l'API REST et la connexion avec un jeton
  externe, puis ajouter un client API pour obtenir l'**App-Token**.
- Un compte GLPI pour la passerelle : *Préférences > Clés d'accès distant* pour générer
  son **jeton d'API** (User-Token). Ses droits s'appliquent : il doit pouvoir lire les
  tickets et ajouter des suivis.
- Une clé API **Mistral** ou **Google Gemini**.

## Installation

1. Déposez votre documentation dans `./faq` : procédures, FAQ, modes opératoires, en
   `.txt`, `.pdf` ou `.docx` (un fichier par sujet).
2. Lancez :

```bash
./install.sh
```

Le script pose quelques questions (adresse GLPI, jetons, fournisseur d'IA), génère les
mots de passe internes, **teste la connexion à GLPI**, puis démarre tout. Les réponses sont
enregistrées dans `.env`, le seul fichier de configuration.

Par défaut la passerelle démarre en **mode à blanc** : elle prépare les suggestions mais
n'écrit rien dans GLPI. Lisez-les avec `docker compose logs -f gateway-worker`.

## Passer en mode réel

Quand les suggestions vous conviennent, dans `.env` :

```bash
DRY_RUN=false
```

puis `docker compose up -d`. Chaque nouveau ticket reçoit alors un **suivi privé**
préfixé `[Suggestion IA - à valider]`, visible des techniciens uniquement. L'IA ne répond
jamais elle-même au demandeur.

Les tickets déjà traités à blanc ne sont pas repris.

## Au quotidien

| Besoin | Commande |
| --- | --- |
| Démarrer ou appliquer un changement de `.env` | `docker compose up -d` |
| Mettre à jour la documentation (après ajout, modification ou suppression dans `./faq`) | `docker compose run --rm gateway-ingest` |
| Voir les suggestions et l'activité | `docker compose logs -f gateway-worker` |
| État (tickets traités par statut) | `curl -H "X-Admin-Key: $(grep ^GATEWAY_ADMIN_KEY= .env \| cut -d= -f2)" http://127.0.0.1:8000/admin/status` |
| Refaire la configuration | `./install.sh --reconfigure` |
| Arrêter | `docker compose down` |

La documentation est **synchronisée** à chaque démarrage : seuls les fichiers nouveaux ou
modifiés sont indexés (aucun coût sinon), et un fichier retiré de `./faq` est retiré de la
base. Tout redémarre seul après un redémarrage du serveur.

L'API de contrôle n'écoute que sur `127.0.0.1` : les commandes `curl` se lancent depuis le
serveur lui-même.

## Données et réseau

- Tickets, documentation et base vectorielle restent sur ce serveur (volume Docker
  `tiqia-glpi_pgvector-data`).
- Connexions sortantes : GLPI (réseau local) et l'API du fournisseur d'IA choisi. Le texte
  des tickets et les extraits de documentation utiles y sont envoyés pour produire chaque
  suggestion.
- La première installation télécharge les images Docker et les dépendances Python.

## En cas de problème

- `docker compose ps` : tous les services doivent être `running`, sauf `gateway-ingest`
  qui s'arrête normalement une fois la documentation synchronisée.
- `docker compose logs gateway-ingest` : documents en échec (`À corriger : …`).
- `docker compose logs gateway-worker` : connexion à GLPI et traitement des tickets.
