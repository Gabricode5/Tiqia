"use client"

import Link from "next/link"
import { ArrowLeft } from "lucide-react"
import { MarketingFooter, MarketingHeader } from "@/components/Marketing"
import { useLocale } from "@/lib/i18n/LocaleContext"
import { btnPrimary } from "@/lib/landing-ui"

// 404 à la charte du site (plus de dégradé ni de texte en dégradé, cf. skill design lot 3).
export default function NotFoundContent() {
    const { messages: t } = useLocale()
    return (
        <div className="landing force-light min-h-dvh flex flex-col">
            <MarketingHeader />
            <main id="contenu" tabIndex={-1} className="outline-none flex-1 px-6 md:px-8 pt-20 pb-24 lg:pt-28">
                <div className="max-w-[1160px] mx-auto">
                    <p className="l-label text-[var(--l-brand)]">Erreur 404</p>
                    <h1 className="mt-5 max-w-[36rem] text-[38px] leading-[1.1] lg:text-[52px] l-display font-normal text-balance">
                        {t.notFound.title}
                    </h1>
                    <p className="mt-5 max-w-[36rem] text-[17px] leading-[27px] text-[var(--l-ink-3)]">{t.notFound.subtitle}</p>
                    <Link href="/" className={`${btnPrimary} mt-10 h-12 gap-2 px-6 text-[15px]`}>
                        <ArrowLeft className="h-4 w-4" strokeWidth={1.75} />
                        {t.notFound.backHome}
                    </Link>
                </div>
            </main>
            <MarketingFooter />
        </div>
    )
}
