import Link from "next/link"
import { JsonLd } from "@/components/JsonLd"
import { CtaBand, Label, MarketingFooter, MarketingHeader, Title } from "@/components/Marketing"
import { btnPrimary, navLink } from "@/lib/landing-ui"
import { TRIAL_MAILTO } from "@/lib/offers"
import { FAQ, faqJsonLd, pageMetadata } from "@/lib/seo"

export const metadata = pageMetadata({
    title: "FAQ, questions des DSI et responsables support",
    description:
        "Fonctionnement, outils compatibles (GLPI, Jira Service Management Cloud), sécurité des données, prérequis, prix et essai gratuit. Les réponses aux questions des services informatiques.",
    path: "/faq",
})


export default function FaqPage() {
    return (
        <div className="landing force-light min-h-screen flex flex-col">
            <JsonLd data={faqJsonLd} />
            <MarketingHeader />

            <main className="flex-1 px-6 md:px-8 pt-16 pb-20 lg:pt-24 lg:pb-28">
                <div className="max-w-[48rem] mx-auto">
                    <Label>FAQ</Label>
                    <Title as="h1" light="Questions" strong="fréquentes" className="mt-5 text-[38px] leading-[1.1] lg:text-[52px]" />
                    <p className="mt-5 text-[17px] leading-[27px] text-[var(--l-ink-3)]">
                        Ce que les DSI et les responsables support nous demandent avant de tester Tiqia sur leurs tickets.
                    </p>

                    <div className="mt-12 divide-y divide-[var(--l-line)] border-y border-[var(--l-line)]">
                        {FAQ.map(({ q, a }) => (
                            <section key={q} className="py-8">
                                <h2 className="text-[18px] leading-[26px] font-medium">{q}</h2>
                                <p className="mt-3 text-[15px] leading-[25px] text-[var(--l-ink-3)]">{a}</p>
                            </section>
                        ))}
                    </div>

                    <div className="mt-12 flex flex-col sm:flex-row sm:items-center gap-4">
                        <a href={TRIAL_MAILTO} className={`${btnPrimary} h-12 px-6 text-[15px] rounded-full`}>Essai gratuit de 14 jours</a>
                        <Link href="/tarifs" className={`${navLink} text-[15px] underline underline-offset-4`}>Voir les tarifs</Link>
                    </div>
                </div>
            </main>

            <CtaBand />
            <MarketingFooter />
        </div>
    )
}
