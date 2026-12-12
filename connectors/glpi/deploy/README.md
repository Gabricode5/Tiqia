# Passerelle Tiqia pour GLPI : installation

Tiqia se branche sur **votre GLPI existant** : il lit les nouveaux tickets et y dépose une
suggestion de réponse en suivi privé, que vos techniciens relisent avant d'envoyer.

L'installation se fait en deux temps : une commande sur le serveur, puis un assistant dans
le navigateur.

## Avant de commencer

- Un serveur Linux avec **Docker** (et le plugin `docker compose`) et `curl`.
- Votre **GLPI 10**, joignable depuis ce serveur, avec l'API REST activée :
  *Configuration › Générale › API* : activer l'API REST et la connexion avec un jeton
  externe, puis ajouter un client API (vous obtenez l'**App-Token**).
- Un compte GLPI pour Tiqia : *Préférences › Clés d'accès distant* pour générer son
  **jeton d'API**. Il doit pouvoir lire les tickets et ajouter des suivis.
- Votre choix d'IA : une clé **Mistral** ou **Google Gemini**, ou l'adresse de **votre
  serveur d'IA local** (Ollama, vLLM, LM Studio…), si aucune donnée ne doit sortir de votre
  réseau.

## 1. Sur le serveur

Facultatif, avant la première installation : pour stocker les données ou lire la
documentation ailleurs qu'à côté du paquet, créez un fichier `.env` avec :

```bash
TIQIA_DATA_DIR=/srv/tiqia/donnees           # données de la base intégrée
TIQIA_DOCS_DIR=/mnt/partage/procedures-it   # vos procédures (.txt, .pdf, .docx)
```

Puis lancez :

```bash
./install.sh
```

Le script vérifie Docker, génère les secrets internes, démarre Tiqia et affiche :

```
Adresse : http://192.168.1.20:8000/installation
Code    : 26061717
```

## 2. Dans le navigateur

Ouvrez l'adresse affichée depuis n'importe quel poste du réseau. L'assistant vous guide en
cinq étapes. **Chaque connexion est testée avant d'être enregistrée.**

1. **Compte administrateur** : le code affiché par `install.sh`, puis votre mot de passe.
2. **Base de données** : la base intégrée, ou votre serveur PostgreSQL existant (il doit
   disposer de l'extension pgvector).
3. **GLPI** : l'adresse de votre GLPI et les deux jetons.
4. **Intelligence artificielle** : un fournisseur par API, ou votre serveur d'IA local.
5. **Documentation et mise en service** : Tiqia indexe vos procédures, puis démarre en
   **mode à blanc** (suggestions préparées, rien n'est écrit dans GLPI).

Ensuite, tout se règle sur la page **http://serveur:8000/reglages** : activer l'écriture
dans GLPI, changer d'IA, modifier les jetons, resynchroniser la documentation.

## Bon à savoir

- **Documentation** : ajoutez, modifiez ou supprimez des fichiers dans le dossier de
  documentation, puis cliquez sur « Resynchroniser » dans les réglages. Seuls les fichiers
  nouveaux ou modifiés sont traités.
- **Changer de modèle de recherche** (dans les réglages) réindexe toute la documentation.
  Les tickets sont mis en attente pendant l'opération, puis repris.
- **Mot de passe oublié** : `./install.sh --reinitialiser-admin` sur le serveur.
- **Redémarrage du serveur** : Tiqia redémarre tout seul.
- **Arrêter** : `docker compose down` dans ce dossier.

## Données et réseau

- Vos tickets, votre documentation et la base de connaissances restent sur vos serveurs.
- Avec un **fournisseur par API**, le texte des tickets et les extraits utiles de la
  documentation sont envoyés au fournisseur pour rédiger chaque suggestion. Avec un
  **serveur d'IA local**, rien ne sort de votre réseau.
- Les pages web sont accessibles sur votre réseau interne (port 8000), protégées par le code
  d'installation puis par le mot de passe administrateur.
- La première installation télécharge les images Docker et les dépendances Python.

## En cas de problème

- `docker compose ps` : tous les services doivent être `running`, sauf `gateway-ingest`
  qui s'arrête normalement après avoir synchronisé la documentation.
- `docker compose logs gateway-web` : assistant et réglages (le code d'installation y figure).
- `docker compose logs gateway-worker` : connexion à GLPI et traitement des tickets.
