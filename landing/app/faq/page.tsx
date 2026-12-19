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

            <main id="contenu" tabIndex={-1} className="outline-none flex-1 px-6 md:px-8 pt-16 pb-20 lg:pt-24 lg:pb-28">
                <div className="max-w-[48rem] mx-auto">
                    <Label>FAQ</Label>
                    <Title as="h1" light="Questions" strong="fréquentes" className="mt-5 text-[38px] leading-[1.1] lg:text-[52px]" />
                    <p className="mt-5 text-[17px] leading-[27px] text-[var(--l-ink-3)]">
                        Ce que les DSI et les responsables support nous demandent avant de tester Tiqia sur leurs tickets.
                    </p>

                    <p className="mt-3 text-[13px] text-[var(--l-ink-3)]">Mis à jour le <time dateTime={FAQ_UPDATED}>17 décembre 2026</time></p>

                    {/* Questions dépliables (details natif) : le texte reste dans le HTML, identique au JSON-LD.
                        La première est ouverte pour montrer qu'on peut déplier. */}
                    <div className="mt-12 divide-y divide-[var(--l-line)] border-y border-[var(--l-line)]">
                        {FAQ.map(({ q, a }, i) => (
                            <details key={q} className="l-faq group" open={i === 0}>
                                <summary className={`flex cursor-pointer list-none items-start justify-between gap-6 py-6 text-left rounded-[6px] ${focusRing}`}>
                                    <h2 className="text-[17px] leading-[26px] font-medium">{q}</h2>
                                    <span className="mt-[1px] inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full border border-[var(--l-line)] text-[var(--l-ink-2)] group-hover:text-[var(--l-ink-1)]">
                                        <Plus className="l-faq-icon h-3.5 w-3.5" strokeWidth={1.75} aria-hidden />
                                    </span>
                                </summary>
                                <p className="pb-7 pr-12 text-[15px] leading-[25px] text-[var(--l-ink-3)]">{a}</p>
                            </details>
                        ))}
                    </div>

                    <p className="mt-10 text-[15px] text-[var(--l-ink-3)]">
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
