"""JiraClient : authentification, recherche JQL, commentaire interne, texte ADF."""
import base64

import pytest

from glpi_connector.jira_client import JiraClient, JiraError, adf_to_text
from tests._jira_fakes import FakeJiraHttp, adf, cloud_issue


def _cloud(http):
    return JiraClient("https://acme.atlassian.net/", "tok", email="bot@acme.test", http=http)


def test_cloud_uses_basic_auth_and_enhanced_search():
    http = FakeJiraHttp([cloud_issue(1, "VPN KO", adf("Connexion expirée", "depuis ce matin"))])
    issues = _cloud(http).search_issues('project = "IT"', limit=5)

    call = http.calls[0]
    assert call["method"] == "POST"
    assert call["url"] == "https://acme.atlassian.net/rest/api/3/search/jql"
    expected = base64.b64encode(b"bot@acme.test:tok").decode()
    assert call["headers"]["Authorization"] == f"Basic {expected}"
    assert call["json"]["jql"] == 'project = "IT"' and call["json"]["maxResults"] == 5
    assert issues == [{
        "id": "10001", "key": "IT-1", "summary": "VPN KO",
        "description": "Connexion expirée\ndepuis ce matin",
        "status": "Waiting for support", "created": "2026-12-16T09:00:00.000+0100",
    }]


def test_datacenter_uses_bearer_and_v2_search():
    http = FakeJiraHttp([cloud_issue(2, "Imprimante", "texte brut DC")])
    client = JiraClient("https://jira.client.local", "pat", deployment="datacenter", http=http)
    issues = client.search_issues("x")
    assert http.calls[0]["url"] == "https://jira.client.local/rest/api/2/search"
    assert http.calls[0]["headers"]["Authorization"] == "Bearer pat"
    assert issues[0]["description"] == "texte brut DC"


def test_internal_comment_is_never_public():
    http = FakeJiraHttp([])
    created = _cloud(http).add_internal_comment("IT-7", "[Suggestion IA - à valider]\n\n1. Faire ceci")
    call = http.writes()[0]
    assert call["url"] == "https://acme.atlassian.net/rest/servicedeskapi/request/IT-7/comment"
    assert call["json"] == {"body": "[Suggestion IA - à valider]\n\n1. Faire ceci", "public": False}
    assert created["id"] == "c-IT-7"


def test_http_error_raises_jira_error():
    http = FakeJiraHttp([], fail_comment_for={"IT-9"})
    with pytest.raises(JiraError, match="403"):
        _cloud(http).add_internal_comment("IT-9", "x")


@pytest.mark.parametrize("kwargs", [
    {"base_url": "", "token": "t", "email": "e"},
    {"base_url": "https://x", "token": "", "email": "e"},
    {"base_url": "https://x", "token": "t", "email": ""},          # Cloud sans e-mail
    {"base_url": "https://x", "token": "t", "deployment": "server"},
])
def test_invalid_configuration_is_rejected(kwargs):
    base_url = kwargs.pop("base_url")
    token = kwargs.pop("token")
    with pytest.raises(JiraError):
        JiraClient(base_url, token, http=FakeJiraHttp([]), **kwargs)


def test_adf_to_text_handles_lists_breaks_and_mentions():
    doc = {"type": "doc", "content": [
        {"type": "paragraph", "content": [
            {"type": "text", "text": "Bonjour "},
            {"type": "mention", "attrs": {"text": "@Support"}},
            {"type": "hardBreak"},
            {"type": "text", "text": "Outlook plante"},
        ]},
        {"type": "bulletList", "content": [
            {"type": "listItem", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "étape 1"}]}]},
        ]},
    ]}
    assert adf_to_text(doc) == "Bonjour @Support\nOutlook plante\nétape 1"
    assert adf_to_text(None) == "" and adf_to_text("brut") == "brut"
