import Link from "next/link"
import { JsonLd } from "@/components/JsonLd"
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion"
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

                    {/* Questions dépliables : Accordion shadcn/ui (Radix, clavier et ARIA gérés).
                        forceMount garde chaque réponse dans le HTML (texte identique au JSON-LD, lisible
                        par les moteurs) ; l'ouverture anime la hauteur réelle par grid-template-rows. */}
                    <Accordion type="multiple" defaultValue={[FAQ[0].q]} className="mt-20 border-y border-[var(--l-line)]">
                        {FAQ.map(({ q, a }) => (
                            <AccordionItem key={q} value={q} className="border-[var(--l-line)]">
                                <AccordionTrigger className={`py-8 rounded-[6px] hover:no-underline [&>svg]:mt-1.5 [&>svg]:size-5 [&>svg]:text-[var(--l-ink-3)] ${focusRing}`}>
                                    <span className="l-display text-[22px] leading-[1.3] tracking-[-0.015em] font-medium text-[var(--l-ink-1)]">{q}</span>
                                </AccordionTrigger>
                                <AccordionContent forceMount className="l-faq-panel">
                                    <p className="l-body pb-9 pr-12">{a}</p>
                                </AccordionContent>
                            </AccordionItem>
                        ))}
                    </Accordion>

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
