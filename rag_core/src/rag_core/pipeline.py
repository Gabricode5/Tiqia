"""Point d'entree public de rag_core : answer(db, question) -> AnswerResult.

Assemble retrieval + prompt a deux couches + generation. Non streame : produit une
suggestion complete destinee a un agent humain.

La passerelle est responsable, en aval, de :
  - prefixer "[Suggestion IA - a valider]",
  - apposer la mention AI Act (rag_core.prompt.AI_ASSISTANCE_DISCLOSURE_FR) si la reponse
    part vers le client final,
  - decider quoi faire de low_confidence (ne pas suggerer, suggerer avec avertissement...).

Hors perimetre : si l'appelant fournit `min_similarity`, la couverture documentaire est
jugee APRES la recherche et AVANT la generation (is_covered). Sujet non couvert => aucun
appel au LLM de redaction, AnswerResult.out_of_scope=True et suggestion vide.

Zone grise : si l'appelant fournit aussi `judge_below`, un score couvert mais < judge_below
est ambigu. On demande alors au modele (un appel court, OUI/NON) si la procedure trouvee
repond vraiment au ticket ; NON ou reponse inexploitable => hors perimetre, sans
redaction. Au-dessus de judge_below, aucun appel supplementaire.
"""
import logging
from dataclasses import dataclass

from sqlalchemy.orm import Session

from rag_core.config import RAG_LOW_CONFIDENCE_DISTANCE
from rag_core.llm.factory import get_embedder, get_generator
from rag_core.prompt import build_prompt, build_relevance_prompt, parse_relevance_verdict
from rag_core.retriever import retrieve


@dataclass
class AnswerResult:
    suggestion: str
    chunk_ids: list[int]
    best_match_distance: float | None
    chunk_count: int
    #: True si aucun chunk, ou si le meilleur chunk depasse RAG_LOW_CONFIDENCE_DISTANCE.
    low_confidence: bool
    #: modele de generation effectivement utilise (nom catalogue).
    model: str
    #: True si la documentation ne couvre pas le sujet (min_similarity) : rien n'a ete genere.
    out_of_scope: bool = False
    #: verdict du controle de pertinence (zone grise) ; None = controle non sollicite.
    relevance_judged: bool | None = None

    @property
    def best_match_similarity(self) -> float | None:
        """Similarite cosinus du meilleur passage (1 - distance), avant reranking."""
        return None if self.best_match_distance is None else 1.0 - self.best_match_distance


def is_covered(best_match_distance: float | None, min_similarity: float) -> bool:
    """La documentation couvre-t-elle le sujet ? Similarite cosinus du meilleur passage
    (1 - distance pgvector `<=>`, mesuree avant reranking) >= min_similarity.
    Aucun passage (base vide) => non couvert. Exactement au seuil => couvert."""
    if best_match_distance is None:
        return False
    # arrondi : 1 - (1 - x) n'est pas toujours exactement x en flottant.
    return round(1.0 - best_match_distance, 9) >= min_similarity


logger = logging.getLogger(__name__)


def judge_relevance(generator, question: str, context: str) -> bool:
    """Le modele estime-t-il que la documentation repond au ticket ? Reponse inexploitable
    => False : dans le doute on se tait (le sujet est alors liste comme non couvert)."""
    # Temperature 0 : verdict stable (a la temperature par defaut, un meme cas limite a
    # donne OUI 1 fois sur 12 lors de la calibration).
    reply = generator.generate(build_relevance_prompt(question, context), temperature=0.0)
    verdict = parse_relevance_verdict(reply)
    if verdict is None:
        logger.warning("Controle de pertinence : reponse inexploitable %r, traitee comme NON.", reply[:80])
        return False
    return verdict


def answer(
    db: Session,
    question: str,
    *,
    client_overlay: str | None = None,
    embedder=None,
    generator=None,
    min_similarity: float | None = None,
    judge_below: float | None = None,
) -> AnswerResult:
    """embedder / generator injectables pour les tests (sinon resolus via le catalogue).
    min_similarity : seuil de couverture documentaire ; None = toujours generer.
    judge_below : haut de la zone grise [min_similarity, judge_below) ou le modele confirme
    la pertinence avant de rediger ; None = pas de controle."""
    embedder = embedder or get_embedder()
    generator = generator or get_generator()

    ctx = retrieve(db, question, embedder=embedder)
    if min_similarity is not None and not is_covered(ctx.best_match_distance, min_similarity):
        return AnswerResult(
            suggestion="",
            chunk_ids=ctx.chunk_ids,
            best_match_distance=ctx.best_match_distance,
            chunk_count=ctx.chunk_count,
            low_confidence=True,
            model=generator.model,
            out_of_scope=True,
        )
    judged = None
    if judge_below is not None and ctx.best_match_distance is not None \
            and round(1.0 - ctx.best_match_distance, 9) < judge_below:
        judged = judge_relevance(generator, question, ctx.context)
        if not judged:
            return AnswerResult(
                suggestion="",
                chunk_ids=ctx.chunk_ids,
                best_match_distance=ctx.best_match_distance,
                chunk_count=ctx.chunk_count,
                low_confidence=True,
                model=generator.model,
                out_of_scope=True,
                relevance_judged=False,
            )
    prompt = build_prompt(question, ctx.context, client_overlay=client_overlay)
    suggestion = generator.generate(prompt).strip()

    low_confidence = (
        ctx.best_match_distance is None
        or ctx.best_match_distance > RAG_LOW_CONFIDENCE_DISTANCE
    )
    return AnswerResult(
        suggestion=suggestion,
        chunk_ids=ctx.chunk_ids,
        best_match_distance=ctx.best_match_distance,
        chunk_count=ctx.chunk_count,
        low_confidence=low_confidence,
        model=generator.model,
        relevance_judged=judged,
    )
