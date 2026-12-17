import Link from "next/link"
import { JsonLd } from "@/components/JsonLd"
import { SiteFooter } from "@/components/SiteFooter"
import { SiteHeader } from "@/components/SiteHeader"
import { btnPrimary, navLink } from "@/lib/landing-ui"
import { CONTACT_EMAIL } from "@/lib/offers"
import { FAQ, faqJsonLd, pageMetadata } from "@/lib/seo"

export const metadata = pageMetadata({
    title: "FAQ pour GLPI, questions des DSI et responsables support",
    description:
        "Fonctionnement, sécurité des données, GLPI communautaire, différence avec GLPI AI, prérequis, prix et essai gratuit. Les réponses aux questions des services informatiques.",
    path: "/faq",
})

const DEMO_MAILTO = `mailto:${CONTACT_EMAIL}?subject=${encodeURIComponent("Demande de démo")}`

export default function FaqPage() {
    return (
        <div className="landing force-light min-h-screen flex flex-col">
            <JsonLd data={faqJsonLd} />
            <SiteHeader showLocale={false} />

            <main className="flex-1 px-6 md:px-8 pt-16 pb-20 lg:pt-24 lg:pb-28">
                <div className="max-w-[48rem] mx-auto">
                    <p className="l-mono text-[12px] text-[var(--l-ink-3)]">Tiqia pour GLPI</p>
                    <h1 className="mt-3 text-[36px] leading-[1.1] lg:text-[44px] font-medium tracking-[-0.03em]">
                        Questions fréquentes
                    </h1>
                    <p className="mt-5 text-[17px] leading-[27px] text-[var(--l-ink-2)]">
                        Ce que les DSI et les responsables support nous demandent avant de tester Tiqia sur leur GLPI.
                    </p>

                    <div className="mt-12 divide-y divide-[var(--l-line)] border-y border-[var(--l-line)]">
                        {FAQ.map(({ q, a }) => (
                            <section key={q} className="py-8">
                                <h2 className="text-[18px] leading-[26px] font-medium">{q}</h2>
                                <p className="mt-3 text-[15px] leading-[25px] text-[var(--l-ink-2)]">{a}</p>
                            </section>
                        ))}
                    </div>

                    <div className="mt-12 flex flex-col sm:flex-row sm:items-center gap-4">
                        <a href={DEMO_MAILTO} className={`${btnPrimary} h-12 px-5 text-[15px]`}>Demander une démo</a>
                        <Link href="/tarifs" className={`${navLink} text-[15px] underline underline-offset-4`}>Voir les tarifs</Link>
                    </div>
                </div>
            </main>

            <SiteFooter />
        </div>
    )
}
