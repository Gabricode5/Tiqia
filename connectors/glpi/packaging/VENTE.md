# Vendre Tiqia pour GLPI (version manuelle)

Le client paie sur **tiqia.fr/tarifs** avec un lien de paiement Stripe. Stripe vous prévient
par e-mail, et vous livrez en une commande.

## Mise en place (une fois)

### 1. Stripe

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

### 2. Le site

Dans Render, service **smartticket-landing** › *Environment*, ajoutez :

| Variable | Exemple |
| --- | --- |
| `NEXT_PUBLIC_GLPI_PRICE_ONPREM` | `1 900 € HT` |
| `NEXT_PUBLIC_GLPI_PRICE_HOSTED` | `2 900 € HT` |
| `NEXT_PUBLIC_STRIPE_LINK_ONPREM` | `https://buy.stripe.com/...` |
| `NEXT_PUBLIC_STRIPE_LINK_HOSTED` | `https://buy.stripe.com/...` |

Puis *Manual Deploy* : les valeurs sont figées au moment du build. Sans prix, la page affiche
« Sur devis » ; sans lien, le bouton devient « Nous contacter » (e-mail de commande).

### 3. Le paquet

Rien à faire : la première livraison construit `dist/tiqia-glpi-<version>.zip` (quelques
minutes), les suivantes le réutilisent. Après une nouvelle version, passez `--version`.

## À chaque vente

1. Stripe vous envoie « Paiement réussi ». Relevez le **nom de la société**, l'**e-mail** et
   la **formule**.
2. Lancez :

   ```bash
   connectors/glpi/packaging/livrer.sh --client "ACME SAS" --email it@acme.fr
   # formule hébergée :
   connectors/glpi/packaging/livrer.sh --client "ACME SAS" --email it@acme.fr --formule hebergee
   ```

3. Tout est dans `dist/clients/` :
   - **Hébergé chez vous** : déposez le zip (370 Mo, trop lourd pour un e-mail) sur un partage
     avec lien (Google Drive, OneDrive, Proton Drive…), collez le lien dans l'e-mail préparé
     (`…-email.txt`) et envoyez-le. Retirez le partage une fois le téléchargement fait.
   - **Hébergé par Tiqia** : envoyez l'e-mail préparé, puis mettez l'instance en service avec
     le client et importez sa licence dans ses réglages.

## Renouvellement

`dist/clients/registre.csv` liste chaque licence avec sa date d'expiration. Quand Stripe a
prélevé le renouvellement, émettez la nouvelle licence à partir de l'**ancienne date
d'expiration** (le client ne perd aucun jour) :

```bash
connectors/glpi/packaging/livrer.sh --client "ACME SAS" --email it@acme.fr \
  --expire 2028-12-12 --licence-seule
```

Joignez le fichier `.tiqia` à l'e-mail préparé : le client l'importe dans **Réglages ›
Licence**, sans réinstaller.

## À garder en sécurité

- `~/.config/tiqia/licence-signing-key.pem` : sauvegarde chiffrée hors de ce PC.
- `dist/clients/` : contient les e-mails et licences de vos clients ; sauvegardez-le aussi.
