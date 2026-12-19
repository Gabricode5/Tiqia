---
name: tiqia-design
description: Checklist design maison de Tiqia (finition CSS, micro-interactions, anti « vibe codé », confiance et accessibilité). À utiliser pour concevoir, auditer ou retoucher une page du site tiqia.fr, de l'app ou un support visuel.
---

# Design Tiqia, la checklist

Tirée de 12 vidéos de référence (sélection de Gab, décembre 2026). Complète le skill `lois-ux`.
Principe directeur : sobre, exact, professionnel. Un DSI doit sentir un logiciel sérieux, pas une démo d'agence.
Toujours cohérent avec la plaquette (Inter, encre #111418, un seul accent bleu #1e4de6, teinte #f2f5fe).

## Méthode
1. Capturer avant (desktop 1440 et mobile 390, page entière).
2. Auditer page par page avec les sections ci-dessous : déjà fait, à faire, non applicable.
3. Appliquer par lots dans l'ordre 1 → 4, un commit par lot.
4. Vérifier en lançant le site : clavier, `prefers-reduced-motion`, aucun débordement mobile (`scrollWidth == innerWidth`), formulaires.
5. Capturer après, rapport fichier par fichier. Rien n'est publié sans accord.

## Typographie et disposition (socle, à vérifier en premier)
- [ ] Deux familles maximum sur tout le site : Schibsted Grotesk (titres) + Instrument Sans (texte), validées par Gab le 19/12/2026. Aucun italique. Code et empreintes en mono système, sans fichier à charger. Mesurer le poids des woff2 chargés avant/après.
- [ ] Échelle : h1 hero `clamp` 44 → 76 px, line-height 1.03, letter-spacing −0.035em ; h1 de page 40 → 64 px ; h2 34 → 52 px ; texte 17-18 px, line-height 1.6. Classes `.l-h1`, `.l-h1-page`, `.l-h2`, `.l-lead`, `.l-body`, `.l-small` dans `landing/app/globals.css`.
- [ ] Un seul mot clé par titre (`<em>` rendu sans italique), en gras, en bleu seulement dans le hero.
- [ ] Largeur de lecture ≤ 60-62 caractères (`max-width: 60ch`).
- [ ] Sections espacées par `.l-section` (96 → 208 px). Le vide est assumé.
- [ ] Hiérarchie par la typo et l'espace : pas de grille de cartes encadrées. Arguments en rangées éditoriales (titre à gauche, points à droite séparés d'un filet).
- [ ] Tout sur la grille du logo (conteneur 1160 px, aligné à gauche), y compris les pages secondaires.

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

Écartées par défaut (gadget ou effet « agence ») : text scramble, text decode, number ticker, odometer, bouton magnétique, velocity tilt, cœur liquide, spotlight hover, curtain menu à liens géants, circle reveal, carousel depth, drag lift, avatar fan out, swipe actions, delete collapse, dark mode wipe, bouton contact flottant. Les proposer à Gab avant de les utiliser.

## Lot 3. Anti « vibe codé »
- [ ] Aucun badge étincelles, aucune icône ✨, aucun « Powered by AI ». On dit « logiciel ».
- [ ] Aucun dégradé violet ou arc-en-ciel, aucun texte en dégradé.
- [ ] Aucune grille d'icônes génériques (3 cartes avec une icône ronde chacune).
- [ ] Aucun chiffre non prouvé (gains, nombre de clients, « x % de temps gagné »). Seuls les faits vérifiables.
- [ ] De vraies captures produit plutôt que des illustrations.
- [ ] Couple typographique : voir le socle ci-dessus. Inter seul fait « SaaS généré par IA ».

## Lot 4. Confiance et accessibilité
- [ ] Un seul bouton principal par écran. Les autres actions en secondaire ou en lien.
- [ ] Lien d'évitement « Aller au contenu » en premier élément focusable.
- [ ] Header fixe sobre, page courante signalée (`aria-current`).
- [ ] FAQ dépliable, contenu toujours dans le HTML (SEO, JSON-LD identique).
- [ ] Date de mise à jour visible sur les pages factuelles (comparatif, FAQ).
- [ ] Formulaire : libellés visibles, erreurs claires à côté du champ, confirmation explicite qui ressemble à une victoire (pic-fin).
- [ ] Lien `mailto` : retour visible au clic et adresse copiable, car beaucoup de postes pro n'ont pas de client mail par défaut.
- [ ] Contraste AA, `lang` correct, images avec `alt` descriptif.
- [ ] UTM sur les liens sortants de campagne (mails, LinkedIn), pas sur la navigation interne.
