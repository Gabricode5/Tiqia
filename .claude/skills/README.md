# Skills Claude Code du projet Tiqia

Chargés automatiquement par Claude Code quand il travaille dans ce dépôt. Garde-fous communs : [`_tiqia/GARDE-FOUS.md`](_tiqia/GARDE-FOUS.md).

## Skills maison (marketing et vente)
| Skill | Usage |
|---|---|
| `positionnement-obviously-awesome` | Pour qui, contre quoi, quelle valeur (page d'accueil, pitch intégrateurs) |
| `message-storybrand` | Le client héros, Tiqia guide, one-liner |
| `contagion-made-to-stick` | Posts LinkedIn et vidéos qui se retiennent |
| `scorecard-marketing` | Diagnostic de qualification au lieu d'un lead magnet |
| `predictable-revenue` | Prospection par référencement (« qui est la bonne personne ? ») |
| `offre-100m` | Augmenter la valeur de l'offre sans baisser le prix |
| `lois-ux` | Audit UX du site et de l'onboarding |
| `marketing-4-competences` | Psychologie, niveau de conscience, accroche, offre |

## Skills tiers (copiés depuis la source officielle, licence MIT incluse dans chaque dossier)
| Skill | Source exacte | Commit |
|---|---|---|
| `antialgorithm` | github.com/mankidev/antialgorithm (SKILL.md, visuals.md, scripts/) | `c40b602` |
| `captions` | github.com/fahniazz/claude-shorts-skills (`skills/captions` + `captions.py` et `words_from_voice.py` tirés de `skills/cartoon-3d-short/templates/scripts`, dont le skill dépend) | `e744eb1` |
| `ecc-marketing-campaign`, `ecc-content-engine`, `ecc-seo`, `ecc-security-review` | github.com/affaan-m/ECC `skills/` | `794513a` (v2.2.3) |
| agents `marketing-agent`, `seo-specialist`, `security-reviewer` (`.claude/agents/`) | github.com/affaan-m/ECC `agents/` | `794513a` |

## Volontairement absents du dépôt
- **Scrolltide AI Studio** : les builds de sa bibliothèque sont © Scrolltide et ne doivent pas être redistribués ; ce dépôt est public. À installer sur le poste (`~/.claude/skills/`).
- **Visualize** : lourd (Node 24, Chrome, modèle de voix de 90 Mo). À installer sur le poste si besoin.
- Le reste d'ECC (72 agents, 329 skills, hooks) : hors sujet pour Tiqia et noierait le contexte.

## Dépendances des scripts
- `antialgorithm/scripts` : Python 3 ; `check.py` demande numpy, Pillow et cairosvg.
- `captions/scripts` : Python 3, Pillow, ffmpeg ; `words_from_voice.py` demande `faster-whisper` (télécharge un modèle au premier usage).

## Autres
- `tiqia-design` : checklist design du site (ex-`design`, renommé pour ne pas se déclencher sur tout travail de design).
- Versions génériques, sans contexte Tiqia, des skills maison : [`../skills-generiques/`](../skills-generiques/README.md) (non chargées dans ce dépôt, source pour l'installation globale).
