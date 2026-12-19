import Link from "next/link"
import { Plus } from "lucide-react"
import { JsonLd } from "@/components/JsonLd"
import { CtaBand, Label, MarketingFooter, MarketingHeader, Title } from "@/components/Marketing"
import { focusRing, navLink } from "@/lib/landing-ui"
import { FAQ, faqJsonLd, pageMetadata } from "@/lib/seo"

export const metadata = pageMetadata({
    title: "FAQ, questions des DSI et responsables support",
    description:
        "Fonctionnement, outils compatibles (GLPI, Jira Service Management Cloud), sécurité des données, prérequis, prix et essai gratuit. Les réponses aux questions des services informatiques.",
    path: "/faq",
})


const FAQ_UPDATED = "2026-12-17"

export default function FaqPage() {
    return (
        <div className="landing force-light min-h-dvh flex flex-col">
            <JsonLd data={faqJsonLd} />
            <MarketingHeader />

            <main id="contenu" tabIndex={-1} className="outline-none flex-1 px-6 md:px-8 pt-20 pb-28 md:pt-28 lg:pt-40 lg:pb-48">
                <div className="max-w-[1160px] mx-auto [&>*]:max-w-[48rem]">
                    <Label>FAQ</Label>
                    <Title as="h1" light="Questions" strong="fréquentes" size="page" className="mt-6 " />
                    <p className="l-lead mt-8">
                        Ce que les DSI et les responsables support nous demandent avant de tester Tiqia sur leurs tickets.
                    </p>

                    <p className="l-small mt-4">Mis à jour le <time dateTime={FAQ_UPDATED}>17 décembre 2026</time></p>

                    {/* Questions dépliables (details natif) : le texte reste dans le HTML, identique au JSON-LD.
                        La première est ouverte pour montrer qu'on peut déplier. */}
                    <div className="mt-20 divide-y divide-[var(--l-line)] border-y border-[var(--l-line)]">
                        {FAQ.map(({ q, a }, i) => (
                            <details key={q} className="l-faq group" open={i === 0}>
                                <summary className={`flex cursor-pointer list-none items-start justify-between gap-6 py-8 text-left rounded-[6px] ${focusRing}`}>
                                    <h2 className="l-display text-[22px] leading-[1.3] tracking-[-0.015em] font-medium">{q}</h2>
                                    <span className="mt-[3px] inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-[var(--l-line)] text-[var(--l-ink-2)] group-hover:text-[var(--l-ink-1)]">
                                        <Plus className="l-faq-icon h-3.5 w-3.5" strokeWidth={1.75} aria-hidden />
                                    </span>
                                </summary>
                                <p className="l-body pb-9 pr-12">{a}</p>
                            </details>
                        ))}
                    </div>

                    <p className="mt-16 text-[17px] text-[var(--l-ink-2)]">
                        Les prix et les prérequis sont détaillés sur la page{" "}
                        <Link href="/tarifs" className={`${navLink} underline underline-offset-4`}>Tarifs</Link>.
                    </p>
                </div>
            </main>

            <CtaBand />
            <MarketingFooter />
        </div>
    )
}
