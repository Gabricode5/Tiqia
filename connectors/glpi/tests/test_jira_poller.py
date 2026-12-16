"""jira_poller.run_once : mode à blanc strict, commentaire interne, idempotence, silence
hors documentation. Jira simulé, aucune base vectorielle."""
from glpi_connector import jira_store
from glpi_connector.jira_client import JiraClient
from glpi_connector.jira_poller import question_text, run_once
from glpi_connector.models import ProcessedJiraIssue, ProcessedTicket
from tests._fakes import FakeAnswer
from tests._jira_fakes import FakeJiraHttp, adf, cloud_issue

ISSUES = [
    cloud_issue(1, "VPN : connexion expirée", adf("Depuis chez moi le VPN ne passe plus.")),
    cloud_issue(2, "Imprimante du couloir", adf("Rien ne sort.")),
    cloud_issue(3, "Commande de chaises", adf("Deux chaises pour le 3e.")),
]


def _client(http):
    return JiraClient("https://acme.atlassian.net", "tok", email="bot@acme.test", http=http)


def _answer(question):
    if "chaises" in question:
        return FakeAnswer("", out_of_scope=True, best_match_similarity=0.61)
    return FakeAnswer(f"1. Piste pour : {question[:30]}")


def test_dry_run_never_writes_to_jira(db):
    http = FakeJiraHttp(ISSUES)
    stats = run_once(db, _client(http), jql="x", dry_run=True, answer_fn=_answer)

    assert http.writes() == []
    assert stats.dry_run == 2 and stats.out_of_scope == 1 and stats.answered == 0
    assert all(p["public"] is False for p in stats.would_post)
    assert stats.would_post[0]["content"].startswith("[Suggestion IA - à valider]")
    assert {r.status for r in db.query(ProcessedJiraIssue).all()} == {"dry_run", "out_of_scope"}


def test_real_mode_posts_internal_comment_with_prefix_and_disclosure(db):
    http = FakeJiraHttp(ISSUES)
    stats = run_once(db, _client(http), jql="x", dry_run=False, answer_fn=_answer)

    writes = http.writes()
    assert stats.answered == 2 and stats.out_of_scope == 1
    assert {w["url"].rsplit("/request/", 1)[1] for w in writes} == {"IT-1/comment", "IT-2/comment"}
    for w in writes:
        assert w["json"]["public"] is False
        assert w["json"]["body"].startswith("[Suggestion IA - à valider]")
        assert "assistance d'une IA" in w["json"]["body"]
    assert db.get(ProcessedJiraIssue, "IT-1").comment_id == "c-IT-1"


def test_out_of_scope_issue_gets_nothing(db):
    http = FakeJiraHttp(ISSUES)
    run_once(db, _client(http), jql="x", dry_run=False, answer_fn=_answer)
    assert not any("IT-3" in w["url"] for w in http.writes())
    row = db.get(ProcessedJiraIssue, "IT-3")
    assert row.status == "out_of_scope" and "0.610" in row.detail


def test_second_pass_does_not_comment_twice(db):
    http = FakeJiraHttp(ISSUES)
    run_once(db, _client(http), jql="x", dry_run=False, answer_fn=_answer)
    stats = run_once(db, _client(http), jql="x", dry_run=False, answer_fn=_answer)
    assert stats.already_processed == 3 and stats.answered == 0
    assert len(http.writes()) == 2


def test_dry_run_issue_is_answered_once_real_mode_is_on(db):
    http = FakeJiraHttp(ISSUES[:1])
    run_once(db, _client(http), jql="x", dry_run=True, answer_fn=_answer)
    stats = run_once(db, _client(http), jql="x", dry_run=False, answer_fn=_answer)
    assert stats.answered == 1 and len(http.writes()) == 1


def test_refused_comment_is_retried_and_does_not_block_others(db):
    http = FakeJiraHttp(ISSUES[:2], fail_comment_for={"IT-1"})
    stats = run_once(db, _client(http), jql="x", dry_run=False, answer_fn=_answer)
    assert stats.errors == 1 and stats.answered == 1
    assert jira_store.is_processed(db, "IT-1") is False        # retenté au prochain passage


def test_jira_flow_leaves_glpi_state_untouched(db):
    run_once(db, _client(FakeJiraHttp(ISSUES)), jql="x", dry_run=False, answer_fn=_answer)
    assert db.query(ProcessedTicket).count() == 0


def test_question_text_combines_summary_and_description():
    assert question_text({"summary": "VPN KO", "description": ""}) == "VPN KO"
    assert question_text({"summary": "VPN KO", "description": "Erreur 809"}) == "VPN KO\nErreur 809"
    assert question_text({"summary": "VPN KO", "description": "VPN KO depuis hier"}) == "VPN KO depuis hier"
    assert question_text({"summary": "", "description": ""}) == ""
