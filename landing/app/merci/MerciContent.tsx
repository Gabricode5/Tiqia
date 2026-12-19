"use client"

import Link from "next/link"
import { SiteHeader } from "@/components/SiteHeader"
import { SkipLink } from "@/components/Marketing"
import { CopyButton } from "@/components/CopyButton"
import { useLocale } from "@/lib/i18n/LocaleContext"
import { btnPrimary, btnSecondary, navLink } from "@/lib/landing-ui"
import { CONTACT_EMAIL } from "@/lib/offers"

export default function MerciContent() {
    const { messages: t } = useLocale()
    const m = t.landing.thanks

    return (
        <div className="landing force-light min-h-dvh flex flex-col">
            <SkipLink />
            <SiteHeader />
            <main id="contenu" tabIndex={-1} className="outline-none flex-1 px-6 md:px-8 pt-16 pb-20 lg:pt-24">
                <div className="max-w-[40rem] mx-auto">
                    <h1 className="text-[36px] leading-[1.1] font-medium tracking-[-0.03em]">{m.title}</h1>
                    <p className="mt-5 text-[17px] leading-[27px] text-[var(--l-ink-2)]">{m.body}</p>

                    <h2 className="mt-12 text-[20px] leading-[28px] font-medium">{m.nextTitle}</h2>
                    <ul className="mt-4 space-y-3 text-[15px] leading-[24px] text-[var(--l-ink-2)]">
                        <li>{m.nextOnPrem}</li>
                        <li>{m.nextHosted}</li>
                    </ul>
                    <Link href="/telecharger" className={`${btnPrimary} mt-6 h-11 px-5 text-[14px]`}>{m.downloadCta}</Link>
                    <p className="mt-6 text-[15px] leading-[24px] text-[var(--l-ink-2)]">{m.prepare}</p>
                    <p className="mt-6 flex flex-wrap items-center gap-x-3 gap-y-2 text-[15px] text-[var(--l-ink-2)]">
                        <span>{m.contactPrefix}<a href={`mailto:${CONTACT_EMAIL}`} className={`${navLink} underline underline-offset-4`}>{CONTACT_EMAIL}</a></span>
                        <CopyButton text={CONTACT_EMAIL} label="Copier" size="sm" />
                    </p>

                    <Link href="/" className={`${btnSecondary} mt-12 h-11 px-5 text-[14px]`}>{m.backHome}</Link>
                </div>
            </main>
        </div>
    )
}
