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


## Lot 0. Méthode designer, animateur, librairie (références 13 à 17, décembre 2026)
Dans cet ordre, jamais l'inverse :
1. **Designer** : identité d'abord (polices, couleurs, grille, responsive desktop et mobile), et la page est vérifiée en capture avant d'être montrée.
2. **Animateur** : le mouvement ensuite, une fois l'identité validée. Apparition au défilement (mots ou lignes), légère parallaxe, révélation par masque. Le mouvement rend « cher » seulement s'il est rare et lent ; il ne remplace jamais une hiérarchie typographique faible.
3. **Librairie** : piocher dans **une seule** librairie de composants animés plutôt que réinventer. Vérifier sa documentation officielle et sa licence avant de l'installer. Pas d'empilement.

**Direction donnée, pas devinée.** Le porteur du projet fixe la direction en une phrase (ex. « minimaliste, premium, aéré, une couleur d'accent, beaucoup de blanc, la typographie porte tout »). Tout choix visuel hors de cette phrase se demande avant. Exemple de direction précise : une seule couleur, le reste noir ou blanc, un sujet centré en très grand, une seule source de lumière, un sol qui reflète au lieu d'un glow sans direction.

### Librairies « anti-slop » repérées (une seule par projet)
| Librairie | Licence vérifiée | Pile | Remarque |
|---|---|---|---|
| Magic UI (magicui.design) | MIT (dépôt GitHub) | React, Tailwind, Motion, registre shadcn | Code copié dans le projet, composants de texte et d'apparition sobres |
| Smooth UI (smoothui.dev) | MIT | React 19, Tailwind v4, Motion + GSAP | Micro-interactions physiques, plus ludique, deux moteurs d'animation |
| Cult UI (cult-ui.com) | MIT | shadcn, Next.js | Composants spectaculaires (globe, dynamic island) |
| Aceternity UI | gratuit + offre payante, licence à relire | Tailwind, Motion | Effets très visibles, souvent « agence » |
| Park UI | à vérifier | Ark UI + Panda CSS | Accessible mais autre pile CSS que Tailwind |
| Spell UI, 8bitcn, Craftwork, Planes | non vérifiées | divers | Dark mode, rétro 8-bit, payant : hors direction minimaliste claire |

Règles d'intégration : copier le source (registre shadcn) plutôt qu'une dépendance opaque, envelopper l'app dans `MotionConfig reducedMotion="user"` (ces librairies ne gèrent pas toujours `prefers-reduced-motion`), mesurer le poids JS ajouté avant/après.

## Checklist de vérification de chaque écran (10 conseils UX/UI)
- [ ] Succès confirmé par une impulsion visuelle (pulse), pas seulement un texte « Enregistré ».
- [ ] Continuité : un élément qui s'ouvre s'étend depuis lui-même (shared element), il ne surgit pas d'ailleurs.
- [ ] Changement d'icône en fondu enchaîné avec léger flou (ex. copier → coche).
- [ ] Retour élastique au-delà du bord sur les zones qui défilent (natif iOS, ne pas casser).
- [ ] Révélations par masque (`clip-path`) plutôt que par simple fondu quand on montre une image.
- [ ] Focus mis en scène : fond assombri derrière un menu ou une modale.
- [ ] Fréquence d'usage : moins on anime une action fréquente (navigation, boutons répétés), mieux c'est.
- [ ] Fitts : cibles grandes et proches (≥ 44 px, bouton principal en bas d'écran sur mobile si pertinent).
- [ ] Hick : moins de choix par écran, un seul bouton principal.
- [ ] Doherty : réaction visible sous 400 ms à chaque action.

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
