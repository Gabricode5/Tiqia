"""Les defaults prudents sont bien en config (pas en dur ailleurs) et corrects."""
import importlib

import pytest

from glpi_connector import config


def test_prudent_defaults():
    assert config.DRY_RUN is True                       # dry-run par défaut
    assert config.RESPONSE_MODE == "suggested"          # seul mode autorisé
    assert config.GLPI_API_VERSION == "10"              # GLPI 10.x
    assert config.GLPI_FOLLOWUP_ITEMTYPE == "ITILFollowup"
    assert config.FOLLOWUP_IS_PRIVATE is True
    assert config.SUGGESTION_PREFIX == "[Suggestion IA - à valider]"
    assert config.GLPI_TICKET_STATUS_FILTER == [1]      # nouveaux uniquement


def test_dry_run_is_strict(monkeypatch):
    """Seule la valeur littérale "false" (casse indifférente) désarme le dry-run."""
    cases = [
        ("false", False), ("False", False), ("FALSE", False), (" false ", False),
        ("true", True), ("0", True), ("", True), ("no", True), ("oui", True),
    ]
    try:
        for value, expected in cases:
            monkeypatch.setenv("DRY_RUN", value)
            reloaded = importlib.reload(config)
            assert reloaded.DRY_RUN is expected, f"DRY_RUN={value!r}"
    finally:
        monkeypatch.delenv("DRY_RUN", raising=False)
        importlib.reload(config)


def test_response_mode_guard_rejects_non_suggested(monkeypatch):
    """Un mode autre que 'suggested' fait échouer le chargement de la config."""
    try:
        monkeypatch.setenv("RESPONSE_MODE", "auto")
        with pytest.raises(RuntimeError, match="RESPONSE_MODE"):
            importlib.reload(config)
    finally:
        monkeypatch.delenv("RESPONSE_MODE", raising=False)
        importlib.reload(config)


def test_relevance_threshold_is_per_embedding_model(monkeypatch):
    """Un seuil calibré pour un modèle ne s'applique jamais à un autre (échelles différentes)."""
    monkeypatch.setattr(config, "RELEVANCE_THRESHOLD", None)
    monkeypatch.setattr(config, "RELEVANCE_THRESHOLDS", {"gemini-embedding-001": 0.70, "mistral-embed": 0.8})
    assert config.relevance_threshold("gemini-embedding-001") == 0.70
    assert config.relevance_threshold("mistral-embed") == 0.8
    assert config.relevance_threshold("bge-m3") == 0.0          # non calibré : pas de filtrage
    monkeypatch.setattr(config, "RELEVANCE_THRESHOLD", 0.55)    # RELEVANCE_THRESHOLD défini
    assert config.relevance_threshold("mistral-embed") == 0.55
    assert config.relevance_threshold("bge-m3") == 0.55


def test_relevance_threshold_env(monkeypatch):
    try:
        monkeypatch.delenv("RELEVANCE_THRESHOLD", raising=False)
        assert importlib.reload(config).RELEVANCE_THRESHOLD is None
        monkeypatch.setenv("RELEVANCE_THRESHOLD", "0")
        assert importlib.reload(config).relevance_threshold("gemini-embedding-001") == 0.0
        monkeypatch.setenv("RELEVANCE_THRESHOLD", "1.5")
        with pytest.raises(RuntimeError, match="RELEVANCE_THRESHOLD"):
            importlib.reload(config)
    finally:
        monkeypatch.delenv("RELEVANCE_THRESHOLD", raising=False)
        importlib.reload(config)


def test_every_api_provider_has_a_calibrated_threshold():
    """Chaque modèle de recherche proposé par API a son seuil mesuré : sans lui, le filtrage
    hors périmètre serait silencieusement désactivé."""
    from glpi_connector import ai_settings

    for _gen, embedding_model in ai_settings.API_PROVIDERS.values():
        assert 0 < config.RELEVANCE_THRESHOLDS[embedding_model] < 1
    assert config.RELEVANCE_THRESHOLDS["mistral-embed"] == 0.76
    assert config.relevance_judge_below("mistral-embed") == 0.83


def test_gray_zone_policy(monkeypatch):
    monkeypatch.setattr(config, "RELEVANCE_THRESHOLD", None)
    assert config.relevance_judge_below("gemini-embedding-001") is None   # pas de zone grise
    assert config.relevance_judge_below("bge-m3") is None                 # non calibré
    monkeypatch.setattr(config, "RELEVANCE_THRESHOLD", 0.8)                # seuil unique imposé
    assert config.relevance_judge_below("mistral-embed") is None
