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
"""
from dataclasses import dataclass

from sqlalchemy.orm import Session

from rag_core.config import RAG_LOW_CONFIDENCE_DISTANCE
from rag_core.llm.factory import get_embedder, get_generator
from rag_core.prompt import build_prompt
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


def answer(
    db: Session,
    question: str,
    *,
    client_overlay: str | None = None,
    embedder=None,
    generator=None,
    min_similarity: float | None = None,
) -> AnswerResult:
    """embedder / generator injectables pour les tests (sinon resolus via le catalogue).
    min_similarity : seuil de couverture documentaire ; None = toujours generer."""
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
    )
