"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { Check, Copy, Download } from "lucide-react"
import { SiteHeader } from "@/components/SiteHeader"
import { useLocale } from "@/lib/i18n/LocaleContext"
import { btnPrimary, btnSecondary, focusRing, navLink } from "@/lib/landing-ui"
import { CONTACT_EMAIL } from "@/lib/offers"
import { FALLBACK_RELEASE, fetchLatestRelease, installCommand, type Release } from "@/lib/download"

const formatSize = (bytes: number) => `${Math.round(bytes / 1_000_000)} Mo`

function CommandBlock({ text, copyLabel, copiedLabel }: { text: string; copyLabel: string; copiedLabel: string }) {
    const [copied, setCopied] = useState(false)
    const copy = async () => {
        try {
            await navigator.clipboard.writeText(text)
            setCopied(true)
            setTimeout(() => setCopied(false), 2000)
        } catch {
            // Presse-papiers refusé : la commande reste sélectionnable à la main.
        }
    }
    return (
        <div className="relative rounded-[12px] border border-[var(--l-line)] bg-[var(--l-raised)]">
            {/* À la ligne plutôt qu'en défilement : la commande reste lisible en entier, jamais sous le bouton. */}
            <pre className="l-mono whitespace-pre-wrap break-all px-4 py-4 pr-28 text-[13px] leading-[21px] text-[var(--l-ink-1)]"><code>{text}</code></pre>
            <button
                type="button"
                onClick={copy}
                className={`${btnSecondary} absolute right-2 top-2 h-8 gap-1.5 px-3 text-[12px]`}
            >
                {copied ? <Check className="h-3.5 w-3.5" strokeWidth={1.5} /> : <Copy className="h-3.5 w-3.5" strokeWidth={1.5} />}
                {copied ? copiedLabel : copyLabel}
            </button>
        </div>
    )
}

export default function TelechargerContent() {
    const { messages: t } = useLocale()
    const d = t.landing.download
    const [release, setRelease] = useState<Release>(FALLBACK_RELEASE)

    useEffect(() => {
        const ctrl = new AbortController()
        fetchLatestRelease(ctrl.signal).then((r) => r && setRelease(r))
        return () => ctrl.abort()
    }, [])

    return (
        <div className="landing force-light min-h-screen flex flex-col">
            <SiteHeader />
            <main className="flex-1 px-6 md:px-8 pt-16 pb-20 lg:pt-24 lg:pb-28">
                <div className="max-w-[52rem] mx-auto">
                    <p className="l-mono text-[12px] text-[var(--l-ink-3)]">{d.eyebrow}</p>
                    <h1 className="mt-3 text-[36px] leading-[1.1] lg:text-[44px] font-medium tracking-[-0.03em]">{d.title}</h1>
                    <p className="mt-5 max-w-[40rem] text-[17px] leading-[27px] text-[var(--l-ink-2)]">{d.subtitle}</p>

                    <section className="mt-12 rounded-[16px] border border-[var(--l-line)] bg-[var(--l-card)] p-8">
                        <dl className="flex flex-wrap gap-x-10 gap-y-3 text-[14px]">
                            <div>
                                <dt className="text-[var(--l-ink-3)]">{d.version}</dt>
                                <dd className="mt-1 l-mono text-[var(--l-ink-1)]">{release.version}</dd>
                            </div>
                            {release.size && (
                                <div>
                                    <dt className="text-[var(--l-ink-3)]">{d.size}</dt>
                                    <dd className="mt-1 l-mono text-[var(--l-ink-1)]">{formatSize(release.size)}</dd>
                                </div>
                            )}
                        </dl>
                        <p className="mt-4 text-[13px] text-[var(--l-ink-3)]">{d.hosting}</p>
                        <div className="mt-8 flex flex-wrap items-center gap-4">
                            <a href={release.url} className={`${btnPrimary} h-12 gap-2 px-6 text-[15px]`}>
                                <Download className="h-4 w-4" strokeWidth={1.5} />
                                {d.button} <span className="l-mono text-[13px] opacity-80">{release.file}</span>
                            </a>
                            <p className="text-[14px] text-[var(--l-ink-2)]">
                                {d.noLicence}{" "}
                                <Link href="/tarifs" className={`${navLink} underline underline-offset-4 rounded-[4px] ${focusRing}`}>{d.seePricing}</Link>
                            </p>
                        </div>
                    </section>

                    <section className="mt-14">
                        <h2 className="text-[20px] leading-[28px] font-medium">{d.commandTitle}</h2>
                        <p className="mt-2 text-[14px] text-[var(--l-ink-2)]">{d.commandDesc}</p>
                        <div className="mt-4">
                            <CommandBlock text={installCommand(release)} copyLabel={d.copy} copiedLabel={d.copied} />
                        </div>
                    </section>

                    <section className="mt-14">
                        <h2 className="text-[20px] leading-[28px] font-medium">{d.stepsTitle}</h2>
                        <ol className="mt-6 space-y-6">
                            {d.steps.map((s, i) => (
                                <li key={s.title} className="flex gap-4">
                                    <span className="l-mono pt-[2px] text-[12px] text-[var(--l-ink-3)]">{String(i + 1).padStart(2, "0")}</span>
                                    <div>
                                        <h3 className="text-[15px] leading-[22px] font-medium">{s.title}</h3>
                                        <p className="mt-1 text-[14px] leading-[22px] text-[var(--l-ink-2)]">{s.desc}</p>
                                    </div>
                                </li>
                            ))}
                        </ol>
                    </section>

                    <section className="mt-14 border-t border-[var(--l-line)] pt-12">
                        <h2 className="text-[20px] leading-[28px] font-medium">{t.landing.pricing.requirementsTitle}</h2>
                        <ul className="mt-6 space-y-3 text-[14px] leading-[22px] text-[var(--l-ink-2)]">
                            {t.landing.pricing.requirements.map((r) => (
                                <li key={r} className="flex gap-3">
                                    <Check className="mt-[3px] h-4 w-4 shrink-0 text-[var(--l-ink-3)]" strokeWidth={1.5} />
                                    {r}
                                </li>
                            ))}
                        </ul>
                    </section>

                    {release.sha256 && (
                        <section className="mt-14">
                            <h2 className="text-[20px] leading-[28px] font-medium">{d.integrityTitle}</h2>
                            <p className="mt-2 text-[14px] text-[var(--l-ink-2)]">{d.integrityDesc}</p>
                            <p className="mt-3 l-mono break-all text-[13px] text-[var(--l-ink-1)]">{release.sha256}</p>
                            <p className="mt-4 text-[14px] text-[var(--l-ink-2)]">{d.integrityCommand}</p>
                            <div className="mt-3">
                                <CommandBlock
                                    text={`curl -fsSLO ${release.url}.sha256 && sha256sum -c ${release.file}.sha256`}
                                    copyLabel={d.copy}
                                    copiedLabel={d.copied}
                                />
                            </div>
                        </section>
                    )}

                    <p className="mt-16 text-[14px] text-[var(--l-ink-2)]">
                        {d.questions}{" "}
                        <a href={`mailto:${CONTACT_EMAIL}`} className={`${navLink} underline underline-offset-4`}>{CONTACT_EMAIL}</a>
                    </p>
                </div>
            </main>
        </div>
    )
}
