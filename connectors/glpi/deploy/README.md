# Passerelle Tiqia pour GLPI : installation

Tiqia se branche sur **votre GLPI existant** : il lit les nouveaux tickets et y dépose une
suggestion de réponse en suivi privé, que vos techniciens relisent avant d'envoyer.

## Avant de commencer

- Un serveur Linux avec **Docker** (et le plugin `docker compose`), `curl` et `unzip`.
  Prévoir 2 Go de RAM et 5 Go de disque libres.
- Votre **GLPI 10**, joignable depuis ce serveur, avec l'API REST activée :
  *Configuration › Générale › API* : activer l'API REST et la connexion avec un jeton
  externe, puis ajouter un client API (vous obtenez l'**App-Token**).
- Un compte GLPI pour Tiqia : *Préférences › Clés d'accès distant* pour générer son
  **jeton d'API**. Il doit pouvoir lire les tickets et ajouter des suivis.
- Votre choix d'IA : une clé **Mistral** (fournisseur européen), ou l'adresse de **votre
  serveur d'IA local** (Ollama, vLLM, LM Studio…), si aucune donnée ne doit sortir de votre
  réseau.

## Installation

Vous avez reçu, après votre commande, un dossier `tiqia-glpi-<version>.zip`. Il contient le
logiciel, votre licence (`licence.tiqia`) et ce guide.

1. Copiez le zip sur le serveur et décompressez-le à l'endroit où Tiqia doit vivre :

```bash
unzip tiqia-glpi-1.0.0-votre-societe.zip
cd tiqia-glpi-1.0.0
./install.sh
```

2. Le terminal affiche une adresse et un code :

```
Ouvrez : http://192.168.1.20:8000/installation
Code   : 38190534
```

3. Ouvrez cette adresse depuis n'importe quel poste du réseau et suivez les étapes.
   **Chaque connexion est testée avant d'être enregistrée.**

| Étape | Ce qui est demandé |
| --- | --- |
| 1. Licence | Le code affiché, puis votre licence (détectée automatiquement dans le dossier) |
| 2. Emplacement | Où ranger les données et où lire votre documentation (un partage réseau est possible) |
| 3. Compte administrateur | Le mot de passe qui protégera la page des réglages |
| 4. Base de données | La base intégrée, ou votre serveur PostgreSQL existant (avec pgvector) |
| 5. GLPI | L'adresse de votre GLPI et ses deux jetons |
| 6. Intelligence artificielle | Un fournisseur par API, ou votre serveur d'IA local |
| 7. Documentation et mise en service | Indexation de vos procédures, démarrage en **mode à blanc** |

Après l'étape 2, le logiciel s'installe (moins d'une minute) et la page passe toute seule à
l'étape 3. Laissez le terminal ouvert jusque-là.

Ensuite, tout se règle sur **http://serveur:8000/reglages** : activer l'écriture dans GLPI,
changer d'IA, modifier les jetons, importer une licence renouvelée, resynchroniser la
documentation.

## Bon à savoir

- **Documentation** : ajoutez, modifiez ou supprimez des fichiers dans le dossier de
  documentation, puis cliquez sur « Resynchroniser » dans les réglages. Seuls les fichiers
  nouveaux ou modifiés sont traités.
- **Changer de modèle de recherche** (dans les réglages) réindexe toute la documentation.
  Les tickets sont mis en attente pendant l'opération, puis repris.
- **Licence** : la page des réglages prévient 30 jours avant l'échéance. Après expiration, un délai de grâce de 15 jours est laissé, puis Tiqia cesse de traiter les tickets jusqu'à l'import de la licence renouvelée.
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
