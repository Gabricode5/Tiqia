---
name: lois-ux
description: Auditer ou concevoir un écran, une page ou l'onboarding de Tiqia avec 9 lois UX (Jakob, esthétique-utilisabilité, Hick, Miller, Fitts, Doherty, Von Restorff, gradient d'objectif, pic-fin). À utiliser pour relire le site, la page tarifs, le formulaire d'essai ou l'onboarding.
---

# 9 lois UX appliquées à Tiqia

Lire d'abord `../_tiqia/GARDE-FOUS.md`. Le site actuel est sobre et professionnel : c'est un atout, on améliore sans tout refaire, maquette d'abord.

| Loi | Règle | Contrôle Tiqia |
|---|---|---|
| Jakob | Ressembler à ce que l'utilisateur connaît déjà. | Navigation et tarifs au format SaaS B2B classique ; captures montrant la vraie interface GLPI. |
| Esthétique-utilisabilité | Ce qui est soigné paraît plus facile. | Alignements, espacements, typo homogène, aucune capture floue. |
| Hick | Plus de choix = décision plus lente. | Un seul bouton principal par écran (« Démarrer l'essai »). Le reste en lien secondaire. |
| Miller | La mémoire de travail est courte. | Formulaire d'essai découpé en 2 ou 3 étapes de quelques champs. |
| Fitts | Une cible grande et proche est plus rapide. | Boutons larges, zone du pouce sur mobile, bouton répété en bas de page. |
| Doherty | Réponse sous 0,4 s ou retour visible immédiat. | État de chargement dès le clic, confirmation instantanée à l'envoi. |
| Von Restorff | L'élément différent est retenu. | Une seule couleur d'accent, réservée à l'action et à la preuve clé (la note privée). |
| Gradient d'objectif | On accélère près du but. | Barre d'onboarding qui démarre déjà entamée (« compte créé ✓ »). |
| Pic-fin | On retient le moment fort et la fin. | Finir l'onboarding sur la première suggestion visible dans un vrai ticket. |

## Méthode d'audit
1. Capturer la page (desktop et mobile).
2. Pour chaque loi : conforme, à corriger, non applicable, avec l'élément précis.
3. Prioriser par impact sur la conversion vers l'essai, puis par effort.
4. Proposer une maquette avant tout changement de code.

## Pièges
- Ajouter des animations au nom de l'esthétique au détriment de la vitesse (Doherty).
- Multiplier les appels à l'action (Hick).
