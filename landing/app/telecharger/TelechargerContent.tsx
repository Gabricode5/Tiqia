"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import { Check, Download } from "lucide-react"
import { SiteHeader } from "@/components/SiteHeader"
import { SkipLink } from "@/components/Marketing"
import { CopyButton } from "@/components/CopyButton"
import { useLocale } from "@/lib/i18n/LocaleContext"
import { btnPrimary, btnSecondary, focusRing, navLink } from "@/lib/landing-ui"
import { CONTACT_EMAIL } from "@/lib/offers"
import { FALLBACK_RELEASE, fetchLatestRelease, installCommand, type Release } from "@/lib/download"

const formatSize = (bytes: number) => `${Math.round(bytes / 1_000_000)} Mo`

function CommandBlock({ text, copyLabel, copiedLabel }: { text: string; copyLabel: string; copiedLabel: string }) {
    return (
        <div className="relative rounded-[12px] border border-[var(--l-line)] bg-[var(--l-raised)]">
            {/* À la ligne plutôt qu'en défilement : la commande reste lisible en entier, jamais sous le bouton.
                Rayon du bouton (pill) dans un bloc de 12 px avec 8 px de marge : rayons imbriqués cohérents. */}
            <pre className="l-mono whitespace-pre-wrap break-all px-4 py-4 pr-28 text-[13px] leading-[21px] text-[var(--l-ink-1)]"><code>{text}</code></pre>
            <CopyButton text={text} label={copyLabel} copiedLabel={copiedLabel} size="sm" className="absolute right-2 top-2" />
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
        <div className="landing force-light min-h-dvh flex flex-col">
            <SkipLink />
            <SiteHeader />
            <main id="contenu" tabIndex={-1} className="outline-none flex-1 px-6 md:px-8 pt-20 pb-28 md:pt-28 lg:pt-40 lg:pb-48">
                <div className="max-w-[1160px] mx-auto [&>*]:max-w-[52rem]">
                    <p className="l-label text-[var(--l-brand)]">{d.eyebrow}</p>
                    <h1 className="l-display l-h1-page mt-6">{d.title}</h1>
                    <p className="l-lead mt-8">{d.subtitle}</p>

                    <section className="mt-20 rounded-[28px] bg-[var(--l-tint)] p-8 lg:p-12">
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

                    <section className="mt-24">
                        <h2 className="l-display text-[30px] leading-[1.15] tracking-[-0.02em]">{d.commandTitle}</h2>
                        <p className="mt-2 text-[14px] text-[var(--l-ink-2)]">{d.commandDesc}</p>
                        <div className="mt-4">
                            <CommandBlock text={installCommand(release)} copyLabel={d.copy} copiedLabel={d.copied} />
                        </div>
                    </section>

                    <section className="mt-24">
                        <h2 className="l-display text-[30px] leading-[1.15] tracking-[-0.02em]">{d.stepsTitle}</h2>
                        <ol className="mt-6 space-y-6">
                            {d.steps.map((s, i) => (
                                <li key={s.title} className="flex gap-4">
                                    <span className="l-num w-8 shrink-0 text-[22px] leading-[1.2] text-[var(--l-brand)]">{String(i + 1).padStart(2, "0")}</span>
                                    <div>
                                        <h3 className="l-h3">{s.title}</h3>
                                        <p className="l-body mt-1">{s.desc}</p>
                                    </div>
                                </li>
                            ))}
                        </ol>
                    </section>

                    <section className="mt-24">
                        <h2 className="l-display text-[30px] leading-[1.15] tracking-[-0.02em]">{t.landing.pricing.requirementsTitle}</h2>
                        <ul className="mt-6 space-y-3 text-[16px] leading-[1.6] text-[var(--l-ink-2)]">
                            {t.landing.pricing.requirements.map((r) => (
                                <li key={r} className="flex gap-3">
                                    <Check className="mt-[5px] h-4 w-4 shrink-0 text-[var(--l-brand)]" strokeWidth={1.5} />
                                    {r}
                                </li>
                            ))}
                        </ul>
                    </section>

                    {release.sha256 && (
                        <section className="mt-24">
                            <h2 className="l-display text-[30px] leading-[1.15] tracking-[-0.02em]">{d.integrityTitle}</h2>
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
