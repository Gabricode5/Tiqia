---
name: scorecard-marketing
description: Concevoir un diagnostic ou quiz de qualification pour Tiqia (méthode scorecard de Daniel Priestley) qui remplace un lead magnet passif et révèle qui est prêt à acheter. À utiliser pour une page de campagne ou un formulaire de qualification.
---

# Scorecard (d'après Daniel Priestley)

Lire d'abord `../_tiqia/GARDE-FOUS.md`.

## Idée centrale
Un livre blanc donne sans rien apprendre. Un diagnostic court donne au prospect un résultat sur lui-même, et nous dit qui il est et s'il est prêt. Le résultat crée l'envie de la suite ; les réponses qualifient.

## Structure
1. **Accroche en question** qui touche une frustration : « Combien de vos demandes de niveau 1 sont déjà documentées ? »
2. **Coordonnées** minimales (prénom, mail pro, entreprise), avant ou après selon le test.
3. **10 à 15 questions oui/non** sur les leviers (meilleures pratiques) : chaque oui = un point.
4. **4 à 5 questions de qualification** : taille, outil de ticketing, volume, échéance, budget, qui décide.
5. **Une question ouverte** : « Quel est le blocage principal aujourd'hui ? »
6. **Résultat** : un score + 3 enseignements personnalisés + une prochaine étape adaptée au profil (essai, démo, ressource).

## Application Tiqia (premier jet)
Leviers (oui/non) : base de connaissances GLPI à jour ; procédures écrites pour les 10 demandes les plus fréquentes ; catégories de tickets fiables ; modèles de réponse partagés ; doc relue dans les 6 derniers mois ; un responsable de la doc ; les techniciens savent où chercher ; GLPI 10 avec API REST activée ; politique claire sur l'hébergement des données...
Qualification : nombre de salariés ; GLPI communautaire, GLPI Network, Jira SM Cloud, autre ; ordre de grandeur des tickets N1/mois ; on-premise ou cloud préféré ; rôle (DSI, responsable support, intégrateur).
Routage : score haut + GLPI 10 + volume → proposer l'essai 14 jours. Score bas → ressource « mettre sa doc en état ». Intégrateur → contact partenaire.

## Règle absolue sur les résultats
Le résultat parle de **préparation** (« votre documentation couvre bien les demandes fréquentes ») et jamais de **gain** (« vous économiserez X heures »). Aucun chiffre de gain, aucune estimation de ROI calculée.

## Livrables
- Liste des questions, logique de score, 3 profils de résultats rédigés, routage.
- Implémentation sur le site seulement après validation de Gab (règle : la vente avant le code).
