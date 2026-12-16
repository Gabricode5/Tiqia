"""Calibre le seuil « hors périmètre » (RELEVANCE_THRESHOLD) pour le modèle d'embedding courant.

Mesure, pour de vrais tickets GLPI, la similarité entre le texte du ticket et le meilleur
passage de la documentation : exactement la valeur que le poller compare au seuil
(distance cosinus pgvector AVANT reranking, cf. rag_core.retriever). Rien n'est écrit,
ni dans GLPI ni en base ; seuls les tickets sont lus et leurs textes envoyés au modèle
d'embedding configuré.

    docker compose exec gateway-web python -m glpi_connector.scripts.calibrer_seuil \\
        --controle 300 --controle 303 --tsv /tmp/calibration.tsv

Affiche : l'état de la base vectorielle (un seul modèle, une seule dimension), la
similarité de chaque sujet avec le document le plus proche, les compteurs couverts / hors
périmètre pour une série de seuils, et le plus grand écart entre deux scores consécutifs
(seuil candidat). Le choix final reste humain : vérifier que les sujets au-dessus ont bien
une procédure et que ceux en dessous n'en ont pas, puis reporter la valeur dans
config.RELEVANCE_THRESHOLDS.
"""
from __future__ import annotations

import argparse
import sys
import time
from collections import defaultdict


def _bar(covered: bool | None, verdict: bool | None = None) -> str:
    if covered is None:
        return ""
    judged = "" if verdict is None else (" (IA : OUI)" if verdict else " (IA : NON)")
    return ("couvert" if covered else "HORS PÉRIMÈTRE") + judged


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--statut", type=int, action="append", help="Statut GLPI (défaut : 1 = Nouveau)")
    parser.add_argument("--limite", type=int, default=400, help="Nombre maximal de tickets lus (défaut 400)")
    parser.add_argument("--controle", type=int, action="append", default=[], help="Ticket à mettre en évidence")
    parser.add_argument("--seuil", type=float, help="Seuil à évaluer (défaut : celui du modèle courant)")
    parser.add_argument("--lot", type=int, default=16, help="Textes par appel d'embedding (défaut 16)")
    parser.add_argument("--pause", type=float, default=1.0, help="Secondes entre deux appels (quotas)")
    parser.add_argument("--sans-juge", action="store_true",
                        help="Ne pas appeler le contrôle de pertinence en zone grise")
    parser.add_argument("--tsv", help="Écrit aussi le détail par ticket dans ce fichier")
    args = parser.parse_args()

    from rag_core.db import SessionLocal as RagSession
    from rag_core.models import KnowledgeChunk

    from glpi_connector import ai_settings, config, runtime_config
    from glpi_connector.db import SessionLocal
    from glpi_connector.glpi_client import GlpiClient
    from glpi_connector.poller import _plain_text

    settings = ai_settings.load_ai_settings()
    embedder, generator = ai_settings.build_ai(settings)
    signature = ai_settings.embedding_signature(settings, embedder.dimension)
    threshold = args.seuil if args.seuil is not None else (config.relevance_threshold(settings.embedding_model) or None)
    judge_below = None if args.sans_juge else config.relevance_judge_below(settings.embedding_model)

    with SessionLocal() as db, RagSession() as rag_db:
        built_with = ai_settings.current_signature(db)
        dims = ai_settings.vector_dimensions(rag_db)
    print(f"IA courante      : {settings.label()}")
    print(f"Base construite  : {built_with}")
    print("Base vectorielle : " + (", ".join(f"{n} passage(s) en dimension {d}" for d, n in sorted(dims.items())) or "vide"))
    if built_with != signature or set(dims) - {embedder.dimension} or not dims:
        print("✘ La base ne correspond pas au modèle courant (ou est vide) : resynchronisez la "
              "documentation dans /reglages, puis relancez.", file=sys.stderr)
        return 1
    print(f"✔ Base homogène : {sum(dims.values())} passage(s), tous en dimension {embedder.dimension} ({signature}).")

    glpi = runtime_config.glpi_settings()
    with GlpiClient(glpi["url"], glpi["app_token"], glpi["user_token"]) as client:
        tickets = client.list_tickets(statuses=args.statut or [1], limit=args.limite)
    by_text: dict[str, list[dict]] = defaultdict(list)
    for ticket in tickets:
        question = _plain_text(ticket)
        if question:
            by_text[question].append(ticket)
    texts = list(by_text)
    print(f"{len(tickets)} ticket(s) lus, {len(texts)} texte(s) distinct(s) à mesurer.\n")

    vectors: list[list[float]] = []
    for start in range(0, len(texts), args.lot):
        if start:
            time.sleep(args.pause)
        vectors.extend(embedder.embed(texts[start:start + args.lot]))

    scored = []   # (similarité, document le plus proche, texte)
    with RagSession() as rag_db:
        for question, vector in zip(texts, vectors):
            chunk, distance = (
                rag_db.query(KnowledgeChunk, KnowledgeChunk.embedding.cosine_distance(vector).label("d"))
                .order_by("d").limit(1).one()
            )
            scored.append((round(1.0 - float(distance), 4), chunk.source or "?", question))
    scored.sort(reverse=True)

    # Zone grise : même contrôle que le poller (même contexte que rag_core.pipeline).
    verdicts: dict[str, bool] = {}
    if threshold and judge_below:
        from rag_core.pipeline import judge_relevance
        from rag_core.retriever import retrieve

        with RagSession() as rag_db:
            for similarity, _source, question in scored:
                if threshold <= similarity < judge_below:
                    ctx = retrieve(rag_db, question, embedder=embedder)
                    verdicts[question] = judge_relevance(generator, question, ctx.context)
                    time.sleep(args.pause)
        print(f"Zone grise [{threshold:.2f} ; {judge_below:.2f}) : {len(verdicts)} contrôle(s) par l'IA "
              f"({generator.model}).\n")

    def covered(similarity: float, question: str) -> bool | None:
        if threshold is None:
            return None
        if similarity < threshold:
            return False
        return verdicts.get(question, True)

    print(f"{'Simil.':>7}  {'Tickets':>7}  {'Document le plus proche':<30} Sujet")
    for similarity, source, question in scored:
        group = by_text[question]
        title = (group[0].get("name") or question)[:60]
        print(f"{similarity:7.4f}  {len(group):7d}  {source[:30]:<30} {title}  "
              f"{_bar(covered(similarity, question), verdicts.get(question))}")

    controls = {tid: None for tid in args.controle}
    for similarity, _source, question in scored:
        for ticket in by_text[question]:
            if ticket["id"] in controls:
                controls[ticket["id"]] = (similarity, question)
    if controls:
        print("\nCas de contrôle :")
        for tid, found in controls.items():
            print(f"  #{tid} : " + ("absent de la liste lue" if found is None else
                                    f"{found[0]:.4f} {_bar(covered(*found), verdicts.get(found[1]))}"))

    weight = {q: len(by_text[q]) for q in texts}
    if threshold is not None:
        kept = sum(weight[q] for s, _src, q in scored if covered(s, q))
        print(f"\nDécision finale : {kept} ticket(s) couverts, {sum(weight.values()) - kept} hors périmètre"
              + (f" ({len(verdicts)} contrôle(s) IA, {sum(weight[q] for q in verdicts)} ticket(s) concernés)"
                 if verdicts else "") + ".")
    print("\nSans contrôle IA, seuil unique :")
    print("\nSeuil   couverts  hors périmètre   (en tickets)")
    low, high = scored[-1][0], scored[0][0]
    candidates = sorted({round(x / 100, 2) for x in range(int(low * 100), int(high * 100) + 2)}
                        | ({round(threshold, 2)} if threshold else set()))
    for t in candidates:
        above_t = sum(weight[q] for s, _src, q in scored if s >= t)
        print(f"{t:5.2f}   {above_t:8d}  {sum(weight.values()) - above_t:14d}" + ("   <- seuil évalué" if threshold and t == round(threshold, 2) else ""))

    gaps = [(scored[i][0] - scored[i + 1][0], scored[i + 1][0], scored[i][0]) for i in range(len(scored) - 1)]
    if gaps:
        gap, below, above = max(gaps)
        print(f"\nPlus grand écart : {below:.4f} -> {above:.4f} ({gap:.4f}) ; milieu {(below + above) / 2:.3f}. "
              "Vérifiez qu'il sépare bien les sujets documentés des autres avant de le retenir.")

    if args.tsv:
        with open(args.tsv, "w", encoding="utf-8") as out:
            out.write("ticket\tsimilarite\tdocument\tverdict_ia\tdecision\ttitre\n")
            for similarity, source, question in scored:
                verdict = {True: "OUI", False: "NON"}.get(verdicts.get(question), "")
                decision = {True: "couvert", False: "hors_perimetre"}.get(covered(similarity, question), "")
                for ticket in by_text[question]:
                    out.write(f"{ticket['id']}\t{similarity}\t{source}\t{verdict}\t{decision}\t"
                              f"{ticket.get('name') or ''}\n")
        print(f"Détail par ticket : {args.tsv}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
