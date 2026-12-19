---
name: design-finition
description: Checklist de finition design (CSS, micro-interactions, anti « vibe codé », confiance et accessibilité) pour concevoir, auditer ou retoucher une page web, une app ou un support visuel, quel que soit le projet.
---

# Checklist de finition design

Complète le skill `ux-lois`. Lire d'abord la charte du projet en cours (polices, couleurs, ton) : elle prime.
Principe directeur : sobre, exact, professionnel. Le résultat doit paraître sérieux, pas une démo.

## Méthode
1. Capturer avant (desktop 1440 et mobile 390, page entière).
2. Auditer page par page avec les sections ci-dessous : déjà fait, à faire, non applicable.
3. Appliquer par lots dans l'ordre 1 → 4, un commit par lot.
4. Vérifier en lançant le site : clavier, `prefers-reduced-motion`, aucun débordement mobile (`scrollWidth == innerWidth`), formulaires.
5. Capturer après, rapport fichier par fichier. Rien n'est publié sans accord.

## Lot 1. Finition CSS
- [ ] Rayons imbriqués : rayon intérieur = rayon extérieur − padding. Jamais deux rayons égaux emboîtés.
- [ ] Bordures semi-transparentes (couleur d'encre en alpha) pour qu'elles se fondent sur fond blanc comme sur fond teinté.
- [ ] Couleurs en OKLCH. Dégradés en `in oklch` pour éviter le gris au milieu.
- [ ] Épaisseur d'icône alignée sur la graisse du texte voisin (texte 400 → stroke 1.5, texte 600 → stroke 2).
- [ ] `100dvh` / `min-h-dvh`, jamais `100vh` (barre d'adresse mobile).
- [ ] Texte des cartes aligné à gauche, un seul point de départ pour l'œil. Centré réservé au hero court.
- [ ] Alignement optique : une icône triangulaire ou une coche se décale de 1 à 2 px pour paraître centrée.
- [ ] Cibles tactiles ≥ 44 px (liens de menu et de pied de page compris).
- [ ] Hover et focus cohérents : même anneau de focus partout, `focus-visible` seulement.
- [ ] Profondeur en sombre par surfaces plus claires, pas par ombres.
- [ ] Carrousel éventuel masqué en fondu sur les bords (`mask-image`).

## Lot 2. Micro-interactions (4 maximum par page)
Autorisées, si elles servent une action réelle :
- Menu qui sort de son bouton (`transform-origin` sur le bouton) ou side drawer.
- Accordéon animé (FAQ).
- Copier → coche (adresse e-mail, commande d'installation).
- Retour immédiat après clic (< 0,4 s) : toast, état de chargement.
- Envoi : bouton → barre de progression → coche dessinée. Shake discret sur erreur.
- Onglets glissants (l'indicateur suit l'onglet actif).
- Apparition échelonnée (stagger) discrète, une seule fois, au chargement.
- Skeleton qui passe le relais au contenu sans coupure.

Règles : toutes neutralisées par `prefers-reduced-motion: reduce`. CSS d'abord, pas de librairie d'animation sans justification. Durées 150 à 300 ms, easing `cubic-bezier(0.22, 1, 0.36, 1)`.

Écartées par défaut (gadget ou effet « agence »), à proposer avant usage : text scramble, text decode, number ticker, odometer, bouton magnétique, velocity tilt, cœur liquide, spotlight hover, curtain menu à liens géants, circle reveal, carousel depth, drag lift, avatar fan out, swipe actions, delete collapse, dark mode wipe, bouton contact flottant.

## Lot 3. Anti « vibe codé »
- [ ] Aucun badge étincelles, aucune icône ✨, aucun « Powered by AI » sauf si le projet le demande.
- [ ] Aucun dégradé violet ou arc-en-ciel, aucun texte en dégradé.
- [ ] Aucune grille d'icônes génériques (3 cartes avec une icône ronde chacune).
- [ ] Aucun chiffre non prouvé (gains, nombre de clients, « x % de temps gagné »). Seuls les faits vérifiables.
- [ ] De vraies captures produit plutôt que des illustrations.
- [ ] Couple typographique : une police de titre, une police simple, validé avec le porteur du projet.

## Lot 4. Confiance et accessibilité
- [ ] Un seul bouton principal par écran. Les autres actions en secondaire ou en lien.
- [ ] Lien d'évitement « Aller au contenu » en premier élément focusable.
- [ ] Header fixe sobre, page courante signalée (`aria-current`).
- [ ] FAQ dépliable, contenu toujours dans le HTML (SEO).
- [ ] Date de mise à jour visible sur les pages factuelles (comparatif, FAQ).
- [ ] Formulaire : libellés visibles, erreurs claires à côté du champ, confirmation explicite qui ressemble à une victoire (pic-fin).
- [ ] Lien `mailto` : retour visible au clic et adresse copiable (beaucoup de postes pro n'ont pas de client mail par défaut).
- [ ] Contraste AA, `lang` correct, images avec `alt` descriptif.
- [ ] UTM sur les liens sortants de campagne (mails, LinkedIn), pas sur la navigation interne.
