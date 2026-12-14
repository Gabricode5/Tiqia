"""Hors périmètre : la documentation ne couvre pas le sujet -> aucune suggestion, ticket
marqué traité, sujet enregistré et restitué dans les réglages."""
from glpi_connector import config, poller, store
from glpi_connector.models import ProcessedTicket, UncoveredTopic
from glpi_connector.poller import run_once
from tests._fakes import FakeAnswer, SpyGlpiClient

TICKETS = [
    {"id": 300, "name": "Badge d'accès défaillant", "content": "<p>Mon badge ne marche plus.</p>",
     "status": 1, "itilcategories_id": 5},
    {"id": 301, "name": "badge d'accès défaillant ", "content": "<p>Badge refusé au portique.</p>",
     "status": 1, "itilcategories_id": 5},
    {"id": 303, "name": "Problème de connexion SAP", "content": "<p>SAP refuse ma connexion.</p>",
     "status": 1, "itilcategories_id": 7},
    {"id": 341, "name": "VPN en échec", "content": "<p>Le VPN refuse la connexion.</p>",
     "status": 1, "itilcategories_id": 0},
]
UNCOVERED = {300, 301, 303}


def _answer(question):
    if "VPN" in question:
        return FakeAnswer("Relancez le client VPN.", best_match_similarity=0.81)
    return FakeAnswer("", out_of_scope=True, best_match_similarity=0.63)


def test_out_of_scope_posts_nothing_and_covered_still_answered(db):
    spy = SpyGlpiClient(TICKETS)
    stats = run_once(db, spy, dry_run=False, answer_fn=_answer, statuses=[1])

    assert stats.out_of_scope == 3 and stats.answered == 1
    assert [f["ticket_id"] for f in spy.followups] == [341]           # seul le sujet couvert
    assert spy.followups[0]["is_private"] is True
    assert spy.followups[0]["content"].startswith(config.SUGGESTION_PREFIX)
    statuses = {r.glpi_ticket_id: r.status for r in db.query(ProcessedTicket).all()}
    assert statuses == {300: "out_of_scope", 301: "out_of_scope", 303: "out_of_scope", 341: "answered"}


def test_out_of_scope_in_dry_run_records_topic_without_writing(db):
    stats = run_once(db, SpyGlpiClient(TICKETS, raise_on_write=True), dry_run=True,
                     answer_fn=_answer, statuses=[1])
    assert stats.out_of_scope == 3 and stats.dry_run == 1
    assert {r.glpi_ticket_id for r in db.query(UncoveredTopic).all()} == UNCOVERED


def test_out_of_scope_ticket_is_not_reprocessed(db):
    run_once(db, SpyGlpiClient(TICKETS), dry_run=False, answer_fn=_answer, statuses=[1])

    calls = []

    def counting(question):
        calls.append(question)
        return _answer(question)

    # Ni en mode réel ni après un retour au mode à blanc : le ticket hors périmètre est clos.
    for dry in (False, True):
        again = run_once(db, SpyGlpiClient(TICKETS, raise_on_write=True), dry_run=dry,
                         answer_fn=counting, statuses=[1])
        assert again.already_processed == 4 and again.out_of_scope == 0
    assert calls == []                                                  # aucun appel IA
    assert db.query(UncoveredTopic).count() == 3                        # pas de doublon


def test_uncovered_topic_is_recorded_with_title_category_and_score(db):
    run_once(db, SpyGlpiClient(TICKETS), dry_run=False, answer_fn=_answer, statuses=[1])
    row = db.get(UncoveredTopic, 303)
    assert row.title == "Problème de connexion SAP"
    assert row.category == "Logiciels > SAP"
    assert abs(row.similarity - 0.63) < 1e-9
    assert row.created_at is not None


def test_summary_groups_by_topic_sorted_by_frequency(db):
    run_once(db, SpyGlpiClient(TICKETS), dry_run=False, answer_fn=_answer, statuses=[1])
    summary = store.uncovered_summary(db)
    assert [(s["category"], s["count"]) for s in summary] == [("Matériel > Badge", 2), ("Logiciels > SAP", 1)]
    assert summary[0]["title"].lower().strip() == "badge d'accès défaillant"


def test_category_lookup_failure_does_not_block(db):
    class Flaky(SpyGlpiClient):
        def get_category_name(self, category_id):
            raise RuntimeError("GLPI indisponible")

    stats = run_once(db, Flaky(TICKETS), dry_run=False, answer_fn=_answer, statuses=[1])
    assert stats.out_of_scope == 3 and stats.errors == 0
    assert db.get(UncoveredTopic, 300).category == ""


def test_production_answer_fn_passes_threshold(db, monkeypatch):
    """La vraie answer_fn transmet RELEVANCE_THRESHOLD à rag_core (décision avant le LLM)."""
    import rag_core.pipeline

    from glpi_connector import ai_settings

    seen = {}

    def fake_answer(_db, _question, **kwargs):
        seen.update(kwargs)
        return FakeAnswer("x")

    monkeypatch.setattr(ai_settings, "build_ai", lambda _s: (type("E", (), {"dimension": 3})(), object()))
    monkeypatch.setattr(ai_settings, "index_ready", lambda *_a: True)
    monkeypatch.setattr(ai_settings, "embedding_signature", lambda *_a: "sig")
    monkeypatch.setattr(rag_core.pipeline, "answer", fake_answer)
    monkeypatch.setattr(config, "RELEVANCE_THRESHOLD", 0.7)
    monkeypatch.setattr("rag_core.db.SessionLocal", lambda: _NullSession())
    monkeypatch.setattr(poller, "_knowledge_base_empty", lambda: False)

    fn = poller._answer_fn_from_settings(db)
    fn("question")
    assert seen["min_similarity"] == 0.7


def _production_fn(db, monkeypatch, *, embedding_model="mistral-embed", empty=False):
    import rag_core.pipeline

    from glpi_connector import ai_settings

    seen = {}

    def fake_answer(_db, _question, **kwargs):
        seen.update(kwargs)
        return FakeAnswer("x")

    settings = ai_settings.AiSettings(mode="api", provider="mistral", api_key="k",
                                      generation_model="mistral-small-latest", embedding_model=embedding_model)
    monkeypatch.setattr(ai_settings, "load_ai_settings", lambda *_a: settings)
    monkeypatch.setattr(ai_settings, "build_ai", lambda _s: (type("E", (), {"dimension": 3})(), object()))
    monkeypatch.setattr(ai_settings, "index_ready", lambda *_a: True)
    monkeypatch.setattr(ai_settings, "embedding_signature", lambda *_a: "sig")
    monkeypatch.setattr(rag_core.pipeline, "answer", fake_answer)
    monkeypatch.setattr("rag_core.db.SessionLocal", lambda: _NullSession())
    monkeypatch.setattr(poller, "_knowledge_base_empty", lambda: empty)
    return poller._answer_fn_from_settings(db), seen


def test_production_threshold_follows_embedding_model(db, monkeypatch):
    """Le seuil appliqué est celui du modèle d'embedding courant ; non calibré = pas de filtre."""
    monkeypatch.setattr(config, "RELEVANCE_THRESHOLD", None)
    monkeypatch.setattr(config, "RELEVANCE_THRESHOLDS", {"mistral-embed": 0.8, "gemini-embedding-001": 0.7})
    fn, seen = _production_fn(db, monkeypatch, embedding_model="mistral-embed")
    fn("q")
    assert seen["min_similarity"] == 0.8
    fn, seen = _production_fn(db, monkeypatch, embedding_model="modele-local-non-calibre")
    fn("q")
    assert seen["min_similarity"] is None


def test_empty_knowledge_base_holds_tickets(db, monkeypatch):
    """Base vide (réindexation ratée, crédit IA épuisé...) : aucun ticket n'est déclaré hors
    périmètre à tort ; ils restent en attente et seront traités une fois la base reconstruite."""
    fn, _seen = _production_fn(db, monkeypatch, empty=True)
    assert fn is None
    monkeypatch.setattr(poller, "_answer_fn_from_settings", lambda _db: None)
    stats = run_once(db, SpyGlpiClient(TICKETS, raise_on_write=True), dry_run=False, statuses=[1])
    assert stats.seen == 0 and db.query(ProcessedTicket).count() == 0


class _NullSession:
    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False


def test_production_passes_gray_zone(db, monkeypatch):
    monkeypatch.setattr(config, "RELEVANCE_THRESHOLD", None)
    monkeypatch.setattr(config, "RELEVANCE_THRESHOLDS", {"mistral-embed": 0.76})
    monkeypatch.setattr(config, "RELEVANCE_JUDGE_BELOW", {"mistral-embed": 0.83})
    fn, seen = _production_fn(db, monkeypatch, embedding_model="mistral-embed")
    fn("q")
    assert seen["min_similarity"] == 0.76 and seen["judge_below"] == 0.83


def test_judged_irrelevant_is_out_of_scope_with_reason(db):
    """Zone grise, procédure jugée hors sujet : rien dans GLPI, motif tracé."""
    def _answer(_q):
        return FakeAnswer("", out_of_scope=True, best_match_similarity=0.78, relevance_judged=False)

    spy = SpyGlpiClient(TICKETS[2:3])
    stats = run_once(db, spy, dry_run=False, answer_fn=_answer, statuses=[1])
    assert stats.out_of_scope == 1 and spy.followups == []
    row = db.get(ProcessedTicket, 303)
    assert row.status == "out_of_scope" and "jugée hors sujet" in row.detail
    assert db.get(UncoveredTopic, 303) is not None
