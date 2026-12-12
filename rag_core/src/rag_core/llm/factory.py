"""Point d'entree de la couche LLM : resout un nom de modele (via le catalogue ferme) en
un Embedder / Generator pret a l'emploi.

    get_generator()            -> Generator sur RAG_GENERATION_MODEL (defaut catalogue)
    get_generator("mistral-large-latest")
    get_embedder()             -> Embedder sur RAG_EMBEDDING_MODEL

Un nom hors catalogue leve UnknownModelError ; un modele du mauvais type leve
ModelKindMismatch ; un fournisseur catalogue sans implementation leve UnknownProviderError.
"""
from functools import lru_cache

from rag_core import config
from rag_core.llm.base import Embedder, Generator, LLMProvider
from rag_core.llm.catalogue import (
    DEFAULT_EMBEDDING_MODEL,
    DEFAULT_GENERATION_MODEL,
    ModelKind,
    resolve,
)
from rag_core.llm.claude import ClaudeProvider
from rag_core.llm.errors import EmbeddingDimensionMismatch, UnknownProviderError
from rag_core.llm.gemini import GeminiProvider
from rag_core.llm.mistral import MistralProvider
from rag_core.llm.openai_compatible import OllamaProvider, OpenAIProvider

# Fournisseur -> implementation. Ajouter un fournisseur de plus = une ligne ici + une
# entree catalogue (ou juste une entree catalogue si le fournisseur existe deja, ex: un
# autre modele Ollama).
_PROVIDERS: dict[str, type[LLMProvider]] = {
    "mistral": MistralProvider,
    "gemini": GeminiProvider,
    "claude": ClaudeProvider,
    "openai": OpenAIProvider,
    "ollama": OllamaProvider,
}


@lru_cache(maxsize=None)
def _provider(name: str) -> LLMProvider:
    try:
        provider_cls = _PROVIDERS[name]
    except KeyError:
        raise UnknownProviderError(name, sorted(_PROVIDERS)) from None
    return provider_cls()


def get_generator(model: str | None = None, *, timeout: float | None = None) -> Generator:
    chosen = model or config.GENERATION_MODEL or DEFAULT_GENERATION_MODEL
    spec = resolve(chosen, expected_kind=ModelKind.GENERATE)
    return Generator(
        provider=_provider(spec.provider),
        model=spec.name,
        timeout=config.REQUEST_TIMEOUT if timeout is None else timeout,
    )


def get_embedder(model: str | None = None, *, timeout: float | None = None) -> Embedder:
    chosen = model or config.EMBEDDING_MODEL or DEFAULT_EMBEDDING_MODEL
    spec = resolve(chosen, expected_kind=ModelKind.EMBED)
    if spec.dimension != config.EMBEDDING_DIMENSION:
        raise EmbeddingDimensionMismatch(spec.name, spec.dimension, config.EMBEDDING_DIMENSION)
    return Embedder(
        provider=_provider(spec.provider),
        model=spec.name,
        dimension=spec.dimension,
        timeout=config.REQUEST_TIMEOUT if timeout is None else timeout,
    )


# --- Construction à partir de réglages fournis au runtime -----------------------------
# Utilisé par la passerelle, dont l'IA se configure APRÈS l'installation (page de réglages)
# au lieu de variables d'environnement figées au démarrage.
#
# - Fournisseurs cloud ("mistral", "gemini", ...) : le modèle reste validé contre le
#   catalogue fermé (surface de support assumée).
# - "local" : le SERVEUR D'IA DU CLIENT (Ollama, vLLM, LM Studio... toute API compatible
#   OpenAI). C'est le client qui choisit et héberge ses modèles : le nom n'est pas validé
#   contre le catalogue, et la dimension d'embedding est mesurée (cf. probe_dimension).
LOCAL_PROVIDER = "local"


def _build_provider(provider: str, *, api_key: str | None, api_url: str | None) -> LLMProvider:
    if provider == LOCAL_PROVIDER:
        return OllamaProvider(api_key=api_key or None, api_url=api_url)
    try:
        provider_cls = _PROVIDERS[provider]
    except KeyError:
        raise UnknownProviderError(provider, sorted([*_PROVIDERS, LOCAL_PROVIDER])) from None
    return provider_cls(api_key=api_key or None, api_url=api_url or None)


def build_generator(
    provider: str, model: str, *, api_key: str | None = None, api_url: str | None = None,
    timeout: float | None = None,
) -> Generator:
    if provider != LOCAL_PROVIDER:
        spec = resolve(model, expected_kind=ModelKind.GENERATE)
        if spec.provider != provider:
            raise UnknownProviderError(f"{provider} (le modèle {model} appartient à {spec.provider})", [spec.provider])
    if not model:
        raise ValueError("Nom du modèle de génération manquant.")
    return Generator(
        provider=_build_provider(provider, api_key=api_key, api_url=api_url),
        model=model,
        timeout=config.REQUEST_TIMEOUT if timeout is None else timeout,
    )


def build_embedder(
    provider: str, model: str, *, dimension: int | None = None, api_key: str | None = None,
    api_url: str | None = None, timeout: float | None = None,
) -> Embedder:
    """`dimension` : obligatoire pour "local" (mesurée par probe_dimension), lue dans le
    catalogue pour les fournisseurs cloud."""
    if provider != LOCAL_PROVIDER:
        spec = resolve(model, expected_kind=ModelKind.EMBED)
        if spec.provider != provider:
            raise UnknownProviderError(f"{provider} (le modèle {model} appartient à {spec.provider})", [spec.provider])
        dimension = spec.dimension
    if not model:
        raise ValueError("Nom du modèle d'embedding manquant.")
    if not dimension:
        raise ValueError(f"Dimension inconnue pour le modèle d'embedding '{model}'.")
    return Embedder(
        provider=_build_provider(provider, api_key=api_key, api_url=api_url),
        model=model,
        dimension=int(dimension),
        timeout=config.REQUEST_TIMEOUT if timeout is None else timeout,
    )


def probe_dimension(
    provider: str, model: str, *, api_key: str | None = None, api_url: str | None = None,
    timeout: float | None = None,
) -> int:
    """Vectorise un texte d'essai et renvoie la dimension obtenue (serveur local : le
    client peut servir n'importe quel modèle d'embedding)."""
    prov = _build_provider(provider, api_key=api_key, api_url=api_url)
    vectors = prov.embed(["test"], model=model, timeout=config.REQUEST_TIMEOUT if timeout is None else timeout)
    if not vectors or not vectors[0]:
        raise ValueError(f"Le modèle '{model}' n'a renvoyé aucun vecteur.")
    return len(vectors[0])
