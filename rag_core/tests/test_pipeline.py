"""pipeline.answer : assemble retrieval + prompt a deux couches + generation."""
import pytest

from rag_core.models import KnowledgeChunk
from rag_core.pipeline import answer, is_covered
from tests._fakes import FakeEmbedder, FakeGenerator, unit_vector


def test_answer_returns_suggestion_and_metadata(db):
    db.add(
        KnowledgeChunk(
            contenu="Politique de retour : 30 jours apres reception.",
            embedding=unit_vector(5),
            source="kb",
        )
    )
    db.commit()

    emb = FakeEmbedder({"Quel est le delai de retour ?": unit_vector(5)})
    gen = FakeGenerator(lambda _p: "Vous disposez de 30 jours.")

    res = answer(db, "Quel est le delai de retour ?", embedder=emb, generator=gen)

    assert res.suggestion == "Vous disposez de 30 jours."
    assert res.chunk_count == 1
    assert res.model == "fake-generate"
    assert res.best_match_distance is not None and res.best_match_distance < 1e-6
    assert res.low_confidence is False


def test_answer_feeds_two_layer_prompt_to_the_generator(db):
    db.add(
        KnowledgeChunk(
            contenu="Le SAV est joignable du lundi au vendredi.",
            embedding=unit_vector(6),
            source="kb",
        )
    )
    db.commit()

    emb = FakeEmbedder({"horaires ?": unit_vector(6)})
    gen = FakeGenerator()
    answer(db, "horaires ?", client_overlay="Vouvoie toujours le client.", embedder=emb, generator=gen)

    prompt = gen.last_prompt
    assert prompt is not None
    # couche 1 avant couche 2
    assert prompt.index("=== REGLES DE SECURITE ===") < prompt.index("=== PERSONNALISATION CLIENT ===")
    # surcouche client injectee
    assert "Vouvoie toujours le client." in prompt
    # contexte RAG injecte
    assert "Le SAV est joignable" in prompt


def test_low_confidence_when_base_is_empty(db):
    emb = FakeEmbedder()
    gen = FakeGenerator(lambda _p: "Je n'ai pas assez d'informations.")
    res = answer(db, "question sans base de connaissance", embedder=emb, generator=gen)

    assert res.chunk_count == 0
    assert res.chunk_ids == []
    assert res.best_match_distance is None
    assert res.low_confidence is True


def test_low_confidence_when_best_match_is_far(db, monkeypatch):
    monkeypatch.setattr("rag_core.pipeline.RAG_LOW_CONFIDENCE_DISTANCE", 0.1)
    db.add(KnowledgeChunk(contenu="sujet A", embedding=unit_vector(10), source="kb"))
    db.commit()
    # question orthogonale au seul chunk => distance cosinus = 1.0 > 0.1
    emb = FakeEmbedder({"sujet totalement different": unit_vector(900)})
    res = answer(db, "sujet totalement different", embedder=emb, generator=FakeGenerator())

    assert res.chunk_count == 1
    assert res.best_match_distance is not None and res.best_match_distance > 0.1
    assert res.low_confidence is True


# --- Couverture documentaire (hors perimetre) ----------------------------------------

@pytest.mark.parametrize(
    "distance, threshold, expected",
    [
        (0.20, 0.70, True),    # similarite 0.80 : au-dessus du seuil
        (0.40, 0.70, False),   # similarite 0.60 : en dessous
        (0.30, 0.70, True),    # similarite 0.70 : exactement au seuil => couvert
        (0.3000001, 0.70, False),  # juste sous le seuil
        (None, 0.70, False),   # base vide : rien ne couvre le sujet
    ],
)
def test_is_covered(distance, threshold, expected):
    assert is_covered(distance, threshold) is expected


class _ForbiddenGenerator:
    model = "interdit"

    def generate(self, prompt, **_kw):
        raise AssertionError("le LLM ne doit pas etre appele pour un sujet non couvert")


def test_out_of_scope_skips_generation(db):
    db.add(KnowledgeChunk(contenu="sujet A", embedding=unit_vector(10), source="kb"))
    db.commit()
    emb = FakeEmbedder({"badge d'acces": unit_vector(900)})   # orthogonal : similarite 0
    res = answer(db, "badge d'acces", embedder=emb, generator=_ForbiddenGenerator(), min_similarity=0.7)

    assert res.out_of_scope is True
    assert res.suggestion == ""
    assert res.best_match_similarity is not None and res.best_match_similarity < 0.7


def test_covered_subject_still_generates(db):
    db.add(KnowledgeChunk(contenu="Procedure VPN", embedding=unit_vector(11), source="kb"))
    db.commit()
    emb = FakeEmbedder({"vpn": unit_vector(11)})               # identique : similarite 1
    res = answer(db, "vpn", embedder=emb, generator=FakeGenerator(lambda _p: "Relancez le VPN."),
                 min_similarity=0.7)

    assert res.out_of_scope is False
    assert res.suggestion == "Relancez le VPN."


# --- Zone grise : controle de pertinence par le modele ------------------------------------
def _at_similarity(sim: float) -> list[float]:
    """Vecteur unitaire de similarite cosinus `sim` avec unit_vector(20)."""
    v = [0.0] * len(unit_vector(0))
    v[20], v[21] = sim, (1 - sim * sim) ** 0.5
    return v


class _CountingGenerator:
    model = "fake-generate"

    def __init__(self, verdict: str):
        self.verdict = verdict
        self.prompts: list[str] = []
        self.temperatures: list = []

    def generate(self, prompt: str, *, temperature=None) -> str:
        self.prompts.append(prompt)
        self.temperatures.append(temperature)
        return self.verdict if "OUI ou NON" in prompt else "Suggestion redigee."


def _gray(db, sim, verdict, judge_below=0.83, min_similarity=0.76):
    db.add(KnowledgeChunk(contenu="Procedure imprimante", embedding=unit_vector(20), source="kb"))
    db.commit()
    gen = _CountingGenerator(verdict)
    res = answer(db, "ticket", embedder=FakeEmbedder({"ticket": _at_similarity(sim)}), generator=gen,
                 min_similarity=min_similarity, judge_below=judge_below)
    return res, gen


def test_gray_zone_no_verdict_stays_silent(db):
    res, gen = _gray(db, 0.80, "NON.")
    assert res.out_of_scope is True and res.suggestion == "" and res.relevance_judged is False
    assert len(gen.prompts) == 1 and "Procedure imprimante" in gen.prompts[0]   # juge seul, pas de redaction


def test_gray_zone_yes_verdict_drafts(db):
    res, gen = _gray(db, 0.80, "Oui")
    assert res.out_of_scope is False and res.suggestion == "Suggestion redigee." and res.relevance_judged is True
    assert len(gen.prompts) == 2
    assert gen.temperatures == [0.0, None]        # juge stable, redaction inchangee


def test_gray_zone_unusable_verdict_is_no(db):
    res, _gen = _gray(db, 0.80, "Peut-etre, cela depend.")
    assert res.out_of_scope is True and res.relevance_judged is False


def test_above_gray_zone_no_extra_call(db):
    res, gen = _gray(db, 0.90, "NON")
    assert res.out_of_scope is False and res.relevance_judged is None and len(gen.prompts) == 1


def test_below_floor_no_call_at_all(db):
    res, gen = _gray(db, 0.70, "OUI")
    assert res.out_of_scope is True and res.relevance_judged is None and gen.prompts == []


@pytest.mark.parametrize("reply,expected", [
    ("OUI", True), ("oui.", True), ("**Oui**", True), ("Yes", True),
    ("NON", False), ("Non, la procédure concerne le VPN.", False), ("no", False),
    ("", None), ("Je ne sais pas", None),
])
def test_parse_relevance_verdict(reply, expected):
    from rag_core.prompt import parse_relevance_verdict
    assert parse_relevance_verdict(reply) is expected


def test_mistral_sends_temperature_only_when_asked(monkeypatch):
    from rag_core.llm import mistral

    sent = []

    class _Resp:
        status_code = 200
        headers = {}

        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": "OUI"}}]}

    def fake_request(_method, _url, **kwargs):
        sent.append(kwargs["json"])
        return _Resp()

    monkeypatch.setattr(mistral.requests, "request", fake_request)
    provider = mistral.MistralProvider(api_key="k")
    provider.generate("p", model="mistral-small-latest", timeout=5)
    provider.generate("p", model="mistral-small-latest", timeout=5, temperature=0.0)
    assert "temperature" not in sent[0] and sent[1]["temperature"] == 0.0
