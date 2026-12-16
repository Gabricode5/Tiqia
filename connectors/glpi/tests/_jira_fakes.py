"""Doublures Jira : un Jira Service Management simulé, sans réseau."""
import json

from tests._fakes import FakeResponse


def adf(*paragraphs: str) -> dict:
    return {
        "type": "doc", "version": 1,
        "content": [{"type": "paragraph", "content": [{"type": "text", "text": p}]} for p in paragraphs],
    }


def cloud_issue(num: int, summary: str, description=None, status="Waiting for support") -> dict:
    return {
        "id": str(10000 + num),
        "key": f"IT-{num}",
        "fields": {
            "summary": summary,
            "description": description,
            "status": {"name": status},
            "created": "2026-12-16T09:00:00.000+0100",
        },
    }


class FakeJiraHttp:
    """Transport HTTP d'un Jira simulé. Enregistre chaque requête ; `fail_comment_for`
    fait refuser le commentaire (403) sur certaines clés."""

    def __init__(self, issues, *, fail_comment_for=()):
        self.issues = issues
        self.calls: list[dict] = []
        self.fail_comment_for = set(fail_comment_for)

    def request(self, method, url, *, headers=None, json=None, params=None, timeout=None):
        self.calls.append({"method": method, "url": url, "headers": headers or {}, "json": json})
        if method == "GET" and url.endswith("/myself"):
            return FakeResponse({"displayName": "Tiqia Bot", "accountId": "abc"})
        if method == "POST" and (url.endswith("/rest/api/3/search/jql") or url.endswith("/rest/api/2/search")):
            limit = (json or {}).get("maxResults", 50)
            return FakeResponse({"issues": self.issues[:limit], "isLast": True})
        if method == "POST" and "/rest/servicedeskapi/request/" in url and url.endswith("/comment"):
            key = url.split("/request/")[1].split("/")[0]
            if key in self.fail_comment_for:
                return FakeResponse({"errorMessage": "forbidden"}, status_code=403)
            return FakeResponse({"id": f"c-{key}", "body": json["body"], "public": json["public"]}, status_code=201)
        return FakeResponse({"error": f"route non mockée: {method} {url}"}, status_code=404)

    def writes(self):
        return [c for c in self.calls if c["method"] not in ("GET", "HEAD")
                and "/search" not in c["url"]]


def payload(call) -> dict:
    return json.loads(json.dumps(call["json"]))
