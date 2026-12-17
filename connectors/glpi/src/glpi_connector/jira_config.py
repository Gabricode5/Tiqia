"""Configuration du connecteur Jira Service Management (démo), lue dans l'environnement.

Pas encore d'écran dans l'assistant d'installation : tout passe par les variables
ci-dessous. Le mode à blanc, la licence et les réglages IA sont ceux de la passerelle
(page /reglages ou .env), partagés avec le flux GLPI.

  JIRA_URL          https://<site>.atlassian.net (Cloud) ou https://jira.client.local (DC)
  JIRA_DEPLOYMENT   cloud (défaut) ou datacenter
  JIRA_EMAIL        Cloud : e-mail du compte de service qui porte le jeton
  JIRA_API_TOKEN    Cloud : jeton d'API Atlassian ; DC : jeton d'accès personnel
  JIRA_PROJECT_KEY  clé du projet de service (ex. IT) ; ignorée si JIRA_JQL est fourni
  JIRA_JQL          requête de sélection, remplace celle construite par défaut
  JIRA_LIST_LIMIT   demandes examinées par passage (défaut 50)
"""
import os


def _default_jql(project_key: str) -> str:
    # Équivalent du statut « nouveau » de GLPI : demande ouverte que personne n'a encore
    # prise en charge, les plus récentes d'abord. Pas de filtre sur la catégorie « À faire » :
    # dans Jira Service Management, « En attente du support » (statut initial d'une
    # demande) est classé « En cours », un tel filtre ne remonterait aucune demande.
    scope = f'project = "{project_key}" AND ' if project_key else ""
    return f'{scope}statusCategory != Done AND assignee is EMPTY ORDER BY created DESC'


def jira_settings() -> dict:
    project_key = os.getenv("JIRA_PROJECT_KEY", "").strip()
    return {
        "url": os.getenv("JIRA_URL", "").strip().rstrip("/"),
        "deployment": os.getenv("JIRA_DEPLOYMENT", "cloud").strip().lower() or "cloud",
        "email": os.getenv("JIRA_EMAIL", "").strip(),
        "token": os.getenv("JIRA_API_TOKEN", "").strip(),
        "jql": os.getenv("JIRA_JQL", "").strip() or _default_jql(project_key),
        "limit": int(os.getenv("JIRA_LIST_LIMIT", "50")),
        "timeout": float(os.getenv("JIRA_HTTP_TIMEOUT", "20")),
    }


def missing(settings: dict) -> list[str]:
    """Variables manquantes pour se connecter, [] si la configuration est complète."""
    needed = {"JIRA_URL": settings["url"], "JIRA_API_TOKEN": settings["token"]}
    if settings["deployment"] == "cloud":
        needed["JIRA_EMAIL"] = settings["email"]
    return [name for name, value in needed.items() if not value]
