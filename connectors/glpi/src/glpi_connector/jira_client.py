"""Client REST Jira Service Management (Cloud et Data Center).

Couvre le strict nécessaire au poller Jira : recherche JQL des nouvelles demandes et
ajout d'un commentaire INTERNE (visible des agents, jamais du demandeur). Le transport
HTTP est injectable (`http=`) pour être testé sans instance Jira réelle.

Authentification :
  - cloud      : Basic <e-mail du compte de service>:<jeton d'API Atlassian>
  - datacenter : Bearer <jeton d'accès personnel (PAT)>

Endpoints :
  - recherche  : POST /rest/api/3/search/jql (Cloud, l'ancien /search est retiré)
                 POST /rest/api/2/search     (Data Center)
  - commentaire: POST /rest/servicedeskapi/request/{clé}/comment, {"public": false}
    Seul Jira Service Management distingue commentaire interne et réponse au client.
    Dans un projet Jira Software, ce point d'entrée refuse la demande : c'est voulu, on
    ne dépose jamais un texte que le demandeur pourrait voir.
"""
from __future__ import annotations

import base64
import logging
from typing import Any

import requests

logger = logging.getLogger(__name__)

DEPLOYMENTS = ("cloud", "datacenter")
_FIELDS = ["summary", "description", "status", "created"]
# Nœuds ADF (Atlassian Document Format) qui terminent une ligne de texte.
_ADF_BLOCKS = {"paragraph", "heading", "listItem", "codeBlock", "blockquote", "rule", "tableRow"}


class JiraError(RuntimeError):
    pass


def adf_to_text(node: Any) -> str:
    """Texte brut d'une description Jira Cloud (ADF). Une chaîne (Data Center) est
    renvoyée telle quelle, None donne ""."""
    if node is None:
        return ""
    if isinstance(node, str):
        return node
    parts: list[str] = []

    def walk(n: Any) -> None:
        if isinstance(n, list):
            for child in n:
                walk(child)
            return
        if not isinstance(n, dict):
            return
        kind = n.get("type")
        if kind == "text":
            parts.append(str(n.get("text") or ""))
        elif kind == "hardBreak":
            parts.append("\n")
        elif kind in ("mention", "emoji", "inlineCard"):
            attrs = n.get("attrs") or {}
            parts.append(str(attrs.get("text") or attrs.get("shortName") or attrs.get("url") or ""))
        walk(n.get("content") or [])
        if kind in _ADF_BLOCKS:
            parts.append("\n")

    walk(node)
    lines = [line.strip() for line in "".join(parts).splitlines()]
    return "\n".join(line for line in lines if line)


class JiraClient:
    def __init__(
        self,
        base_url: str,
        token: str,
        *,
        email: str = "",
        deployment: str = "cloud",
        http: Any = None,
        timeout: float = 20.0,
    ):
        deployment = (deployment or "cloud").strip().lower()
        if deployment not in DEPLOYMENTS:
            raise JiraError(f"Déploiement Jira inconnu : {deployment!r} (attendu : cloud ou datacenter).")
        if not base_url or not token:
            raise JiraError("Adresse Jira et jeton requis.")
        if deployment == "cloud" and not email:
            raise JiraError("Jira Cloud : l'e-mail du compte associé au jeton d'API est requis.")
        self.base_url = base_url.rstrip("/")
        self.deployment = deployment
        self._api = "3" if deployment == "cloud" else "2"
        if deployment == "cloud":
            raw = f"{email}:{token}".encode()
            self._auth = f"Basic {base64.b64encode(raw).decode()}"
        else:
            self._auth = f"Bearer {token}"
        self._http = http or requests.Session()
        self._timeout = timeout

    # Symétrie avec GlpiClient : Jira est sans session, rien à ouvrir ni fermer.
    def __enter__(self) -> JiraClient:
        return self

    def __exit__(self, *_exc) -> None:
        return None

    # -- bas niveau -----------------------------------------------------------------
    def _request(self, method: str, path: str, **kwargs) -> Any:
        url = f"{self.base_url}/{path.lstrip('/')}"
        headers = {
            "Authorization": self._auth,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        resp = self._http.request(method, url, headers=headers, timeout=self._timeout, **kwargs)
        try:
            resp.raise_for_status()
        except Exception as exc:  # noqa: BLE001
            raise JiraError(f"Jira {method} {path} -> {getattr(resp, 'status_code', '?')}: {exc}") from exc
        if resp.status_code == 204 or not resp.content:
            return None
        return resp.json()

    # -- lecture ------------------------------------------------------------------
    def myself(self) -> dict:
        """Compte utilisé par le connecteur : sert de test de connexion."""
        return self._request("GET", f"rest/api/{self._api}/myself") or {}

    def search_issues(self, jql: str, *, limit: int = 50) -> list[dict]:
        """Demandes correspondant à la requête JQL, une seule page (comme pour GLPI, le
        poller ne regarde que les plus récentes à chaque passage). Résultat normalisé :
        {id, key, summary, description (texte brut), status, created}."""
        path = f"rest/api/{self._api}/search/jql" if self.deployment == "cloud" else "rest/api/2/search"
        payload = {"jql": jql, "maxResults": max(1, int(limit)), "fields": _FIELDS}
        data = self._request("POST", path, json=payload) or {}
        issues = []
        for raw in data.get("issues") or []:
            fields = raw.get("fields") or {}
            issues.append({
                "id": str(raw.get("id") or ""),
                "key": str(raw.get("key") or ""),
                "summary": str(fields.get("summary") or "").strip(),
                "description": adf_to_text(fields.get("description")).strip(),
                "status": str((fields.get("status") or {}).get("name") or ""),
                "created": str(fields.get("created") or ""),
            })
        return [i for i in issues if i["key"]]

    # -- écriture -----------------------------------------------------------------
    def add_internal_comment(self, issue_key: str, body: str) -> dict:
        """Commentaire INTERNE (public=false) sur la demande. APPEL D'ÉCRITURE.
        Aucun paramètre ne permet de le rendre public : l'humain garde la main."""
        result = self._request(
            "POST",
            f"rest/servicedeskapi/request/{issue_key}/comment",
            json={"body": body, "public": False},
        )
        return result or {}

    # -- outillage de démo (création de demandes de test) ---------------------------
    def list_service_desks(self) -> list[dict]:
        data = self._request("GET", "rest/servicedeskapi/servicedesk") or {}
        return list(data.get("values") or [])

    def list_request_types(self, service_desk_id: str) -> list[dict]:
        data = self._request("GET", f"rest/servicedeskapi/servicedesk/{service_desk_id}/requesttype") or {}
        return list(data.get("values") or [])

    def create_request(self, service_desk_id: str, request_type_id: str, summary: str, description: str) -> dict:
        payload = {
            "serviceDeskId": str(service_desk_id),
            "requestTypeId": str(request_type_id),
            "requestFieldValues": {"summary": summary, "description": description},
        }
        return self._request("POST", "rest/servicedeskapi/request", json=payload) or {}
