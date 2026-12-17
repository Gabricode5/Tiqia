"""Worker Jira : attend sa configuration et une licence, boucle sans dormir en trop."""
from glpi_connector import jira_config, jira_worker
from tests._jira_fakes import FakeJiraHttp, cloud_issue

SETTINGS = {
    "url": "https://acme.atlassian.net", "deployment": "cloud", "email": "bot@acme.test",
    "token": "tok", "jql": "project = IT", "limit": 10, "timeout": 5.0,
}


class _FakeSession:
    def __enter__(self):
        return object()

    def __exit__(self, *a):
        return False


def _patch(monkeypatch, settings):
    monkeypatch.setattr(jira_config, "jira_settings", lambda: dict(settings))
    calls = []
    monkeypatch.setattr(jira_worker, "run_once", lambda db, client, **kw: calls.append(kw) or _Stats())
    monkeypatch.setattr(jira_worker, "SessionLocal", lambda: _FakeSession())
    return calls


class _Stats:
    seen = already_processed = answered = dry_run = out_of_scope = skipped_empty = errors = 0


def test_loops_with_licence_and_configuration(monkeypatch, licensed):
    calls = _patch(monkeypatch, SETTINGS)
    slept = []
    jira_worker.run_forever(_max_iterations=3, _sleep=slept.append)
    assert len(calls) == 3 and calls[0] == {"jql": "project = IT", "limit": 10}
    assert slept == [jira_worker.config.POLL_INTERVAL_SECONDS] * 2


def test_nothing_processed_without_licence(monkeypatch):
    calls = _patch(monkeypatch, SETTINGS)
    jira_worker.run_forever(_max_iterations=2, _sleep=lambda s: None)
    assert calls == []


def test_nothing_processed_while_jira_not_configured(monkeypatch, licensed):
    calls = _patch(monkeypatch, {**SETTINGS, "token": ""})
    jira_worker.run_forever(_max_iterations=2, _sleep=lambda s: None)
    assert calls == []


def test_default_jql_targets_untaken_requests_of_the_project(monkeypatch):
    monkeypatch.setenv("JIRA_PROJECT_KEY", "IT")
    monkeypatch.delenv("JIRA_JQL", raising=False)
    assert jira_config.jira_settings()["jql"] == 'project = "IT" AND statusCategory != Done AND assignee is EMPTY ORDER BY created DESC'
    monkeypatch.setenv("JIRA_JQL", "filter = 123")
    assert jira_config.jira_settings()["jql"] == "filter = 123"


def test_missing_lists_required_variables():
    assert jira_config.missing({**SETTINGS, "url": "", "email": ""}) == ["JIRA_URL", "JIRA_EMAIL"]
    assert jira_config.missing({**SETTINGS, "deployment": "datacenter", "email": ""}) == []


def test_check_reports_connection_and_issues(monkeypatch, capsys):
    http = FakeJiraHttp([cloud_issue(5, "Outlook bloqué")])
    real = jira_worker.JiraClient
    monkeypatch.setattr(jira_worker, "JiraClient", lambda *a, **k: real(*a, **{**k, "http": http}))
    assert jira_worker.check(dict(SETTINGS)) == 0
    out = capsys.readouterr().out
    assert "Tiqia Bot" in out and "IT-5" in out
    assert [c for c in http.calls if "/comment" in c["url"]] == []   # --check n'écrit rien
