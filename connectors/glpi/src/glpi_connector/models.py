"""Schéma de la base d'état du connecteur."""
from sqlalchemy import Column, DateTime, Float, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from glpi_connector import config
from glpi_connector.db import Base


class ProcessedTicket(Base):
    """Un ticket GLPI déjà traité par le poller. Clé = l'id GLPI du ticket :
    garantit qu'un ticket n'est jamais retraité, y compris après redémarrage du worker
    (l'état vit en base, pas en mémoire du process)."""

    __tablename__ = "processed_tickets"

    glpi_ticket_id = Column(Integer, primary_key=True, autoincrement=False)
    # answered | dry_run | out_of_scope | skipped_empty | error
    status = Column(String(32), nullable=False)
    followup_id = Column(Integer, nullable=True)          # id du ITILFollowup créé (mode réel)
    suggestion_chars = Column(Integer, nullable=True)
    detail = Column(Text, nullable=True)                  # message d'erreur éventuel
    tenant_id = Column(
        UUID(as_uuid=True), nullable=False, server_default=config.CONNECTOR_TENANT_ID, index=True
    )
    processed_at = Column(DateTime(timezone=True), server_default=func.now())


class UncoveredTopic(Base):
    """Ticket « hors périmètre » : la documentation ne couvrait pas son sujet, aucune
    suggestion n'a été déposée. Agrégé dans les réglages (sujets à documenter en priorité)."""

    __tablename__ = "uncovered_topics"

    glpi_ticket_id = Column(Integer, primary_key=True, autoincrement=False)
    title = Column(String(255), nullable=False)
    category = Column(String(255), nullable=False, default="")
    similarity = Column(Float, nullable=True)   # meilleur passage trouvé (pour diagnostic)
    tenant_id = Column(
        UUID(as_uuid=True), nullable=False, server_default=config.CONNECTOR_TENANT_ID, index=True
    )
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class GatewaySetting(Base):
    """Réglages modifiables après l'installation (page /reglages) : clé -> valeur JSON.
    Priment sur les variables d'environnement équivalentes (cf. glpi_connector.ai_settings)."""

    __tablename__ = "gateway_settings"

    key = Column(String(64), primary_key=True)
    value = Column(Text, nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class IngestedSource(Base):
    """Un document du dossier de base de connaissances déjà indexé dans rag_core.

    Permet une synchronisation idempotente (glpi_connector.kb_sync) : un fichier dont
    l'empreinte n'a pas changé n'est jamais ré-embeddé, un fichier modifié est réindexé,
    un fichier retiré du dossier est retiré de la base. Sans ce registre, relancer
    l'ingestion dupliquait tous les chunks."""

    __tablename__ = "ingested_sources"

    source = Column(String(500), primary_key=True)        # nom du fichier = knowledge_chunk.source
    sha256 = Column(String(64), nullable=False)
    category = Column(String(50), nullable=True)
    chunks = Column(Integer, nullable=False, default=0)
    tenant_id = Column(
        UUID(as_uuid=True), nullable=False, server_default=config.CONNECTOR_TENANT_ID, index=True
    )
    ingested_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ProcessedJiraIssue(Base):
    """Une demande Jira Service Management déjà traitée (connecteur Jira, démo).

    Table distincte de processed_tickets : une clé Jira (« IT-42 ») n'est pas un id GLPI,
    et mélanger les deux exposerait à des collisions. Même cycle de vie que pour GLPI :
    answered | dry_run | out_of_scope | skipped_empty | error."""

    __tablename__ = "processed_jira_issues"

    issue_key = Column(String(64), primary_key=True)
    status = Column(String(32), nullable=False)
    comment_id = Column(String(64), nullable=True)        # id du commentaire interne créé
    suggestion_chars = Column(Integer, nullable=True)
    detail = Column(Text, nullable=True)
    tenant_id = Column(
        UUID(as_uuid=True), nullable=False, server_default=config.CONNECTOR_TENANT_ID, index=True
    )
    processed_at = Column(DateTime(timezone=True), server_default=func.now())
