"""Assistant d'installation (/installation) et page de réglages (/reglages).

Les tests de connexion réels (GLPI, base, IA) sont remplacés par des doublures : on vérifie
ici le parcours, la protection d'accès et ce qui est enregistré.
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from glpi_connector import config, runtime_config, web
from glpi_connector.main import app

PASSWORD = "mot-de-passe-solide"


@pytest.fixture
def client(_schema, monkeypatch):
    import rag_core.models  # noqa: F401
    from rag_core.db import Base as RagBase
    from rag_core.db import engine as rag_engine

    with rag_engine.connect() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        conn.commit()
    RagBase.metadata.create_all(rag_engine)
    for var in ("MISTRAL_API_KEY", "GEMINI_API_KEY", "GLPI_URL", "GLPI_APP_TOKEN", "GLPI_USER_TOKEN"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr(config, "GATEWAY_ADMIN_KEY", "cle-de-signature-test")
    monkeypatch.setattr(web, "throttle", web.web_auth.LoginThrottle())
    calls = {"sync": 0, "restart": 0, "glpi": [], "db": []}
    monkeypatch.setattr(web, "start_background_sync", lambda: calls.__setitem__("sync", calls["sync"] + 1) or True)
    monkeypatch.setattr(web, "_schedule_restart", lambda *a, **k: calls.__setitem__("restart", calls["restart"] + 1))
    monkeypatch.setattr(web, "test_glpi", lambda url, a, u: calls["glpi"].append((url, a, u)) or "GLPI OK")
    monkeypatch.setattr(web, "test_database", lambda url: calls["db"].append(url) or "Base OK")

    def fake_test_ai(settings):
        if settings.mode == "local":
            settings.embedding_dimension = 768
        return settings, "IA OK"

    monkeypatch.setattr(web, "test_ai", fake_test_ai)
    c = TestClient(app, follow_redirects=False)
    c.calls = calls
    runtime_config.ensure_setup_code()
    return c


def _code():
    return runtime_config.load()["setup_code"]


def _licence_step(c, licence):
    return c.post("/installation/licence", data={"code": _code(), "licence": licence})


def _account(c, licence):
    """Étapes 1 à 3 : licence, emplacement (déjà fixé hors installateur), compte."""
    assert _licence_step(c, licence).status_code == 303
    assert c.post("/installation/emplacement", data={}).status_code == 303
    return c.post("/installation/compte", data={"password": PASSWORD, "password2": PASSWORD})


def _full_install(c, licence, write_glpi=False):
    assert _account(c, licence).status_code == 303
    assert c.post("/installation/base", data={"db_mode": "bundled"}).status_code == 303
    assert c.post("/installation/glpi", data={
        "glpi_url": "http://localhost:8080", "app_token": "app", "user_token": "user",
    }).status_code == 303
    assert c.post("/installation/ia", data={"mode": "api", "provider": "mistral", "api_key": "m-key"}).status_code == 303
    return c.post("/installation/documentation", data={"write_glpi": "1"} if write_glpi else {})


# --- Assistant -------------------------------------------------------------------------
def test_root_sends_to_installation_until_done(client):
    assert client.get("/").headers["location"] == "/installation"
    page = client.get("/installation")
    assert page.status_code == 200 and "Code d'installation" in page.text


def test_wrong_setup_code_is_rejected(client, issue_licence):
    r = client.post("/installation/licence", data={"code": "00000000x", "licence": issue_licence()})
    assert "Code d&#x27;installation incorrect" in r.text
    assert "licence" not in runtime_config.load()


def test_forged_or_expired_licence_blocks_installation(client, issue_licence):
    header, line = issue_licence().strip().splitlines()
    forged = f"{header}\n{line[:-4]}AAAA\n"   # signature altérée
    assert "pas une licence" in _licence_step(client, "texte quelconque").text
    assert "Signature invalide" in _licence_step(client, forged).text
    expired = issue_licence(days=-60)
    assert "expirée" in _licence_step(client, expired).text
    assert "licence" not in runtime_config.load() and runtime_config.load().get("setup_step", 0) == 0


def test_licence_file_in_install_dir_is_detected(client, issue_licence, tmp_path, monkeypatch):
    monkeypatch.setattr(web, "INSTALL_DIR", tmp_path)
    (tmp_path / "licence.tiqia").write_text(issue_licence(client="ACME SAS"), encoding="utf-8")
    page = client.get("/installation")
    assert "Licence trouvée" in page.text and "ACME SAS" in page.text
    r = client.post("/installation/licence", data={"code": _code(), "licence": ""})
    assert r.status_code == 303
    from glpi_connector import licensing
    assert licensing.current_licence().client == "ACME SAS"


def test_password_rules(client, issue_licence):
    _licence_step(client, issue_licence())
    client.post("/installation/emplacement", data={})
    short = client.post("/installation/compte", data={"password": "court", "password2": "court"})
    assert "au moins" in short.text
    mismatch = client.post("/installation/compte", data={"password": PASSWORD, "password2": PASSWORD + "x"})
    assert "ne correspondent pas" in mismatch.text


def test_later_steps_require_the_admin_session(client, issue_licence):
    _account(client, issue_licence())
    anonymous = TestClient(app, follow_redirects=False)
    r = anonymous.post("/installation/glpi", data={"glpi_url": "http://x", "app_token": "a", "user_token": "u"})
    assert r.status_code == 303 and client.calls["glpi"] == []


def test_steps_cannot_be_skipped(client, issue_licence):
    _account(client, issue_licence())
    r = client.post("/installation/ia", data={"mode": "api", "provider": "mistral", "api_key": "k"})
    assert r.headers["location"] == "/installation"
    assert "ai" not in runtime_config.load()


def test_full_installation_saves_everything(client, issue_licence):
    r = _full_install(client, issue_licence())
    assert r.headers["location"].startswith("/reglages")
    data = runtime_config.load()
    assert data["setup_complete"] is True and "setup_code" not in data      # code à usage unique
    assert data["dry_run"] is True and data["followup_private"] is True     # mode à blanc par défaut
    assert data["glpi"] == {"url": "http://host.docker.internal:8080/apirest.php", "app_token": "app", "user_token": "user"}
    assert data["database"] == {"mode": "bundled"} and client.calls["restart"] == 0
    assert data["ai"]["provider"] == "mistral" and data["ai"]["generation_model"] == "mistral-small-latest"
    assert client.calls["sync"] == 1
    assert client.get("/installation").headers["location"] == "/reglages"


def test_external_database_is_tested_then_triggers_restart(client, issue_licence):
    _account(client, issue_licence())
    r = client.post("/installation/base", data={"db_mode": "external", "db_url": "postgresql://u:p@localhost:5433/tiqia"})
    assert r.status_code == 200 and "redémarre" in r.text
    assert client.calls["db"] == ["postgresql://u:p@host.docker.internal:5433/tiqia"]
    assert runtime_config.external_database_url() == "postgresql://u:p@host.docker.internal:5433/tiqia"
    assert client.calls["restart"] == 1


def test_failed_glpi_test_saves_nothing(client, monkeypatch, issue_licence):
    _account(client, issue_licence())
    client.post("/installation/base", data={"db_mode": "bundled"})

    def boom(*a):
        raise RuntimeError("ERROR_GLPI_LOGIN_USER_TOKEN")
    monkeypatch.setattr(web, "test_glpi", boom)
    r = client.post("/installation/glpi", data={"glpi_url": "http://glpi", "app_token": "a", "user_token": "bad"})
    assert "GLPI a refusé les jetons" in r.text and "glpi" not in runtime_config.load()


def test_local_ai_measures_dimension(client, issue_licence):
    _account(client, issue_licence())
    client.post("/installation/base", data={"db_mode": "bundled"})
    client.post("/installation/glpi", data={"glpi_url": "http://glpi", "app_token": "a", "user_token": "u"})
    client.post("/installation/ia", data={
        "mode": "local", "local_url": "http://localhost:11434/v1",
        "local_generation_model": "qwen2.5", "local_embedding_model": "nomic-embed-text",
    })
    ai = runtime_config.load()["ai"]
    assert ai["local_url"] == "http://host.docker.internal:11434/v1" and ai["embedding_dimension"] == 768


def test_cross_site_post_is_refused(client, issue_licence):
    r = client.post("/installation/licence", headers={"Origin": "http://site-malveillant.example"},
                    data={"code": _code(), "licence": issue_licence()})
    assert r.status_code == 403


# --- Réglages ----------------------------------------------------------------------------
def test_settings_require_login(client, issue_licence):
    _full_install(client, issue_licence())
    stranger = TestClient(app, follow_redirects=False)
    page = stranger.get("/reglages")
    assert "Mot de passe" in page.text and "Intelligence artificielle" not in page.text
    assert stranger.post("/reglages/mode", data={"write_glpi": "1"}).status_code == 303
    assert runtime_config.load()["dry_run"] is True


def test_login_and_toggle_write_mode(client, issue_licence):
    _full_install(client, issue_licence())
    browser = TestClient(app, follow_redirects=False)
    assert browser.post("/reglages/connexion", data={"password": "faux"}).status_code == 401
    ok = browser.post("/reglages/connexion", data={"password": PASSWORD})
    assert ok.status_code == 303 and web.web_auth.SESSION_COOKIE in ok.cookies
    page = browser.get("/reglages")
    assert "Intelligence artificielle" in page.text and "Mode à blanc" in page.text
    browser.post("/reglages/mode", data={"write_glpi": "1"})
    assert runtime_config.load()["dry_run"] is False


def test_login_is_throttled(client, issue_licence):
    _full_install(client, issue_licence())
    browser = TestClient(app, follow_redirects=False)
    for _ in range(5):
        browser.post("/reglages/connexion", data={"password": "faux"})
    assert browser.post("/reglages/connexion", data={"password": PASSWORD}).status_code == 429


def test_secrets_never_echoed_in_pages(client, issue_licence):
    _full_install(client, issue_licence())
    page = client.get("/reglages").text
    assert "m-key" not in page and ">app<" not in page and "value='user'" not in page


def test_old_env_values_do_not_skip_wizard_steps(client, monkeypatch, issue_licence):
    # Régression constatée en réel : un GLPI_URL resté dans .env + le mot de passe créé à
    # l'étape 1 faisaient croire l'installation terminée, et sautaient les étapes 2 à 5.
    monkeypatch.setenv("GLPI_URL", "http://ancien-glpi/apirest.php")
    monkeypatch.setenv("GLPI_APP_TOKEN", "ancien-app")
    monkeypatch.setenv("GLPI_USER_TOKEN", "ancien-user")
    _account(client, issue_licence())
    assert not runtime_config.setup_complete()
    page = client.get("/installation?etape=4")
    assert "Base de données" in page.text
    assert client.post("/installation/base", data={"db_mode": "bundled"}).headers["location"] == "/installation?etape=5"
    # Les valeurs de l'ancien .env pré-remplissent l'étape GLPI (jetons conservés si laissés vides).
    client.post("/installation/glpi", data={"glpi_url": "http://ancien-glpi", "app_token": "", "user_token": ""})
    assert client.calls["glpi"][-1] == ("http://ancien-glpi/apirest.php", "ancien-app", "ancien-user")


@pytest.mark.parametrize("raw,expected", [
    ("GLPI initSession -> 401: 401 Client Error: Unauthorized", "GLPI a refusé les jetons"),
    ("HTTPConnectionPool(host='x', port=11434): Max retries exceeded (Caused by NewConnectionError: Connection refused)", "Serveur injoignable"),
    ('connection to server failed: FATAL:  password authentication failed for user "u"', "PostgreSQL a refusé"),
    ("l'extension pgvector n'est pas installée sur ce serveur PostgreSQL.", "pgvector manque"),
])
def test_friendly_errors(raw, expected):
    assert expected in web.friendly_error(RuntimeError(raw))



# --- Installateur (avant le logiciel) et licence dans les réglages -----------------------
def test_preinstaller_records_chosen_folders_then_hands_over(client, issue_licence, monkeypatch):
    monkeypatch.setattr(web, "PREINSTALL", True)
    assert _licence_step(client, issue_licence()).status_code == 303
    r = client.post("/installation/emplacement", data={"data_dir": "/srv/tiqia/donnees", "docs_dir": "/mnt/procedures it"})
    assert "Installation du logiciel en cours" in r.text and client.calls["restart"] == 1
    assert runtime_config.load()["locations"] == {"data_dir": "/srv/tiqia/donnees", "docs_dir": "/mnt/procedures it"}
    assert runtime_config.load()["setup_step"] == 2
    # Les étapes suivantes appartiennent au logiciel : l'installateur fait patienter.
    assert "Installation du logiciel en cours" in client.get("/installation").text


@pytest.mark.parametrize("bad", ["../../etc", "/srv/$(reboot)", "dossier;rm", "a\nb"])
def test_preinstaller_refuses_dangerous_paths(client, issue_licence, monkeypatch, bad):
    monkeypatch.setattr(web, "PREINSTALL", True)
    _licence_step(client, issue_licence())
    r = client.post("/installation/emplacement", data={"data_dir": bad, "docs_dir": "./documentation"})
    assert "Chemin refusé" in r.text and "locations" not in runtime_config.load()


def test_renewal_licence_can_be_imported_in_settings(client, issue_licence):
    _full_install(client, issue_licence(days=5))
    page = client.get("/reglages").text
    assert "Votre licence expire dans" in page
    r = client.post("/reglages/licence", data={"licence": issue_licence(days=365, formule="hebergee")})
    assert "Licence importée" in r.text and "Hébergée par Tiqia" in r.text
    refused = client.post("/reglages/licence", data={"licence": "faux"})
    assert "Licence refusée" in refused.text


def test_settings_list_uncovered_topics_by_frequency(client, issue_licence):
    from glpi_connector import store
    from glpi_connector.db import SessionLocal
    from glpi_connector.models import UncoveredTopic

    with SessionLocal() as db:                  # base partagée avec d'autres tests
        db.query(UncoveredTopic).delete()
        db.commit()
    _full_install(client, issue_licence())
    assert "Aucun pour l'instant" in client.get("/reglages").text
    with SessionLocal() as db:
        store.record_uncovered(db, 300, title="Badge d'accès défaillant", category="Matériel > Badge", similarity=0.63)
        store.record_uncovered(db, 301, title="Badge d'accès défaillant", category="Matériel > Badge", similarity=0.62)
        store.record_uncovered(db, 303, title="Problème <SAP>", category="", similarity=0.64)
    page = client.get("/reglages").text
    assert "Sujets non couverts par la documentation" in page
    badge, sap = page.index("Badge d&#x27;accès défaillant"), page.index("Problème &lt;SAP&gt;")
    assert badge < sap                                          # le plus fréquent d'abord
    assert "<td class='n'>2</td>" in page and "Matériel &gt; Badge" in page


def test_gemini_is_not_offered_nor_accepted(client, issue_licence):
    """IA européenne : Gemini n'apparaît plus dans le formulaire et un envoi forgé est refusé."""
    assert _account(client, issue_licence()).status_code == 303
    assert client.post("/installation/base", data={"db_mode": "bundled"}).status_code == 303
    assert client.post("/installation/glpi", data={
        "glpi_url": "http://localhost:8080", "app_token": "app", "user_token": "user",
    }).status_code == 303
    page = client.get("/installation")
    assert "Mistral (UE)" in page.text and "Gemini" not in page.text and "gemini" not in page.text
    r = client.post("/installation/ia", data={"mode": "api", "provider": "gemini", "api_key": "g-key"})
    assert "ai" not in runtime_config.load()
    assert "Fournisseur inconnu" in r.text or r.status_code == 303
