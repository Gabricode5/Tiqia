"""Crée des demandes de test dans un Jira Service Management (préparation de démo).

  python -m glpi_connector.scripts.jira_demo_seed --list
      affiche les centres de services et leurs types de demande (ids à reprendre)
  python -m glpi_connector.scripts.jira_demo_seed --desk 1 --type 10 --file demandes.json
      crée une demande par entrée {"summary", "description"} du fichier

Mêmes variables d'environnement que le worker Jira (JIRA_URL, JIRA_EMAIL, JIRA_API_TOKEN,
JIRA_DEPLOYMENT). À réserver à une instance de test : le script ÉCRIT dans Jira.
"""
import argparse
import json
import sys
from pathlib import Path

from glpi_connector import jira_config
from glpi_connector.jira_client import JiraClient, JiraError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m glpi_connector.scripts.jira_demo_seed")
    parser.add_argument("--list", action="store_true", help="lister centres de services et types de demande")
    parser.add_argument("--desk", help="id du centre de services")
    parser.add_argument("--type", dest="request_type", help="id du type de demande")
    parser.add_argument("--file", type=Path, help="fichier JSON de demandes")
    args = parser.parse_args(argv)

    settings = jira_config.jira_settings()
    absent = jira_config.missing(settings)
    if absent:
        print(f"Variables manquantes : {', '.join(absent)}")
        return 2
    client = JiraClient(settings["url"], settings["token"], email=settings["email"],
                        deployment=settings["deployment"], timeout=settings["timeout"])
    try:
        if args.list:
            for desk in client.list_service_desks():
                print(f"Centre de services {desk.get('id')} : {desk.get('projectName')} ({desk.get('projectKey')})")
                for rtype in client.list_request_types(desk["id"]):
                    print(f"    type {rtype.get('id')} : {rtype.get('name')}")
            return 0
        if not (args.desk and args.request_type and args.file):
            parser.error("--desk, --type et --file sont requis pour créer des demandes")
        demandes = json.loads(args.file.read_text(encoding="utf-8"))
        for item in demandes:
            created = client.create_request(args.desk, args.request_type, item["summary"], item.get("description", ""))
            print(f"Créée : {created.get('issueKey')}  {item['summary']}")
    except JiraError as exc:
        print(f"Échec : {exc}")
        return 1
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
