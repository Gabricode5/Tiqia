# Vendre Tiqia pour GLPI

Le logiciel se télécharge librement sur **tiqia.fr/telecharger**, à partir d'un fichier hébergé
en France (Scaleway, Paris). Il ne fonctionne qu'avec une **licence signée**, seule chose propre
au client : après le paiement Stripe, une commande produit la licence et l'e-mail qui la livre.

## Mise en place (une fois)

### 1. Stockage du logiciel : Scaleway Object Storage (Paris)

1. Créez un compte sur scaleway.com et un projet (ex. « Tiqia »).
2. *Object Storage › Créer un bucket* : nom `tiqia-telechargement`, région **Paris (fr-par)**,
   visibilité **privée** (les fichiers publiés sont rendus lisibles un par un, la liste du
   bucket reste fermée).
3. *IAM › Clés API › Générer une clé* (de préférence pour une application dédiée, limitée à
   Object Storage). Notez la clé d'accès et la clé secrète.
4. Sur ce poste :

   ```bash
   mkdir -p ~/.config/tiqia
   cp connectors/glpi/packaging/telechargement.env.example ~/.config/tiqia/telechargement.env
   chmod 600 ~/.config/tiqia/telechargement.env
   # puis renseignez SCW_ACCESS_KEY et SCW_SECRET_KEY dans ce fichier
   ```

   Tant que le sous-domaine (étape 5) n'est pas prêt, mettez
   `TIQIA_DOWNLOAD_BASE_URL=https://tiqia-telechargement.s3.fr-par.scw.cloud`.
5. Sous-domaine **telechargement.tiqia.fr** : *Edge Services › Créer un pipeline* sur le bucket
   `tiqia-telechargement`, domaine personnalisé `telechargement.tiqia.fr`, certificat
   **Let's Encrypt géré par Scaleway**. Chez votre registrar (là où est géré tiqia.fr), ajoutez
   l'enregistrement que Scaleway indique :

   | Type | Nom | Valeur |
   | --- | --- | --- |
   | CNAME | `telechargement` | `<identifiant-du-pipeline>.svc.edge.scw.cloud` |

   Une fois le certificat actif, remettez
   `TIQIA_DOWNLOAD_BASE_URL=https://telechargement.tiqia.fr`.
6. Autorisez le site à lire la version publiée (une seule fois) :

   ```bash
   connectors/glpi/packaging/publier.sh --init
   ```

### 2. Stripe

1. Créez un compte sur stripe.com. Le **mode test** suffit pour tout essayer ; le mode réel
   demande votre entité (SIRET, compte bancaire).
2. *Catalogue de produits › Ajouter un produit*, une fois par formule :
   - « Tiqia pour GLPI, hébergé chez vous » : prix **récurrent annuel** (la licence dure un
     an ; Stripe facturera le renouvellement tout seul) ;
   - « Tiqia pour GLPI, hébergé par Tiqia » : idem.
3. *Paramètres › Taxes* : activez Stripe Tax ou fixez la TVA (20 %), et cochez la collecte du
   numéro de TVA intracommunautaire (clients professionnels).
4. *Liens de paiement › Nouveau*, un par produit :
   - champ personnalisé obligatoire « Nom de la société » (il devient le nom dans la licence) ;
   - collecte de l'adresse de facturation ;
   - *Après le paiement* › rediriger vers `https://tiqia.fr/merci`.
5. *Paramètres › Notifications* : activez l'e-mail « Paiement réussi ».
6. *Paramètres › E-mails clients* : activez l'envoi des reçus et factures.

### 3. Le site

Dans Render, service **smartticket-landing** › *Environment* :

| Variable | Exemple |
| --- | --- |
| `NEXT_PUBLIC_GLPI_PRICE_ONPREM` | `1 900 € HT` |
| `NEXT_PUBLIC_GLPI_PRICE_HOSTED` | `2 900 € HT` |
| `NEXT_PUBLIC_STRIPE_LINK_ONPREM` | `https://buy.stripe.com/...` |
| `NEXT_PUBLIC_STRIPE_LINK_HOSTED` | `https://buy.stripe.com/...` |
| `NEXT_PUBLIC_DOWNLOAD_BASE_URL` | `https://telechargement.tiqia.fr` (même valeur que `TIQIA_DOWNLOAD_BASE_URL`) |
| `NEXT_PUBLIC_GLPI_VERSION` | `1.1.0` (affichée seulement si `latest.json` est injoignable) |

Puis *Manual Deploy* : les valeurs sont figées au moment du build. Sans prix, la page affiche
« Sur devis » ; sans lien, le bouton devient « Nous contacter » (e-mail de commande).

## Publier une version

Le numéro de version est dans `connectors/glpi/VERSION`. Pour une nouvelle version, augmentez-le
puis :

```bash
connectors/glpi/packaging/publier.sh
```

Le script construit le paquet s'il manque (`dist/tiqia-glpi-<version>.zip`, sans licence),
refuse un zip qui contiendrait une licence, l'envoie sur le bucket avec son empreinte SHA-256,
met à jour `latest.json` (la page **tiqia.fr/telecharger** annonce alors la nouvelle version,
sans redéployer le site), puis vérifie le téléchargement en ligne de commande comme un client.
Une version publiée n'est jamais réécrite : nouvelle version = nouveau numéro.

## À chaque vente

1. Stripe vous envoie « Paiement réussi ». Relevez le **nom de la société**, l'**e-mail** et
   la **formule**.
2. Lancez **une** commande :

   ```bash
   connectors/glpi/packaging/livrer.sh --client "ACME SAS" --email it@acme.fr
   # formule hébergée par Tiqia :
   connectors/glpi/packaging/livrer.sh --client "ACME SAS" --email it@acme.fr --formule hebergee
   ```

3. Dans `dist/clients/` :
   - `acme-sas-<date>.eml` : l'e-mail prêt à envoyer, licence jointe (`licence.tiqia`), avec
     la commande d'installation en une ligne. Ouvrez-le (Thunderbird, Outlook, Apple Mail),
     vérifiez, envoyez.
   - `acme-sas-<date>-email.txt` : le même texte, à copier-coller si vous écrivez depuis Gmail
     sur le web (joignez alors `acme-sas-<date>.tiqia`).
4. Formule hébergée : mettez l'instance en service avec le client et importez sa licence dans
   ses réglages.

Si la version n'est pas encore en ligne, `livrer.sh` le signale : lancez `publier.sh` avant
d'envoyer l'e-mail.

Client dont le serveur n'a pas accès à Internet : `--avec-zip` produit, comme avant, un zip
contenant le logiciel et sa licence, à déposer sur un partage.

## Licence d'essai

Pour un prospect choisi, pas d'inscription en libre-service :

```bash
connectors/glpi/packaging/livrer.sh --client "Prospect SAS" --email it@prospect.fr --essai
```

Licence de 14 jours (`--duree-jours N` pour une autre durée) et e-mail d'essai, avec le même
lien de téléchargement. À l'achat, émettez une licence normale : le client la colle dans
**Réglages › Licence**, sans réinstaller.

## Renouvellement

`dist/clients/registre.csv` liste chaque licence avec sa date d'expiration. Quand Stripe a
prélevé le renouvellement, émettez la nouvelle licence à partir de l'**ancienne date
d'expiration** (le client ne perd aucun jour) :

```bash
connectors/glpi/packaging/livrer.sh --client "ACME SAS" --email it@acme.fr \
  --expire 2028-12-12 --licence-seule
```

L'e-mail contient la licence en texte et en pièce jointe : le client la colle dans
**Réglages › Licence**, sans réinstaller. Côté logiciel : préavis dans les réglages 30 jours
avant l'échéance, puis 15 jours de grâce, puis arrêt du traitement des tickets jusqu'à l'import
de la licence renouvelée.

## À garder en sécurité

- `~/.config/tiqia/licence-signing-key.pem` : sauvegarde chiffrée hors de ce PC.
- `~/.config/tiqia/telechargement.env` : clés Scaleway (révocables dans la console).
- `dist/clients/` : contient les e-mails et licences de vos clients ; sauvegardez-le aussi.
