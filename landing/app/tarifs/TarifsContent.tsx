"use client"

import { Check } from "lucide-react"
import { CtaBand, Label, MarketingFooter, MarketingHeader, Title } from "@/components/Marketing"
import { CopyButton } from "@/components/CopyButton"
import { MailtoLink } from "@/components/MailtoLink"
import { RevealBlock } from "@/components/Reveal"
import { useLocale } from "@/lib/i18n/LocaleContext"
import { btnPrimary, btnSecondary, navLink } from "@/lib/landing-ui"
import { CONTACT_EMAIL, OFFERS, TRIAL_MAILTO, type PlanId } from "@/lib/offers"

export default function TarifsContent() {
    const { messages: t } = useLocale()
    const p = t.landing.pricing
    // Titre de la charte : première phrase en graisse légère, seconde en graisse forte.
    const cut = p.title.indexOf(". ") + 1
    const titleLight = p.title.slice(0, cut)
    const titleStrong = p.title.slice(cut + 1)

    return (
        <div className="landing force-light min-h-dvh flex flex-col">
            <MarketingHeader />

            <main id="contenu" tabIndex={-1} className="outline-none flex-1 px-6 md:px-8 pt-20 pb-28 md:pt-28 lg:pt-40 lg:pb-48">
                <div className="max-w-[1160px] mx-auto">
                    <Label>{p.eyebrow}</Label>
                    <Title as="h1" light={titleLight} strong={titleStrong} size="page" className="mt-6 max-w-[44rem]" />
                    <p className="l-lead mt-8">{p.subtitle}</p>

                    <div className="mt-20 grid md:grid-cols-2 gap-6 lg:gap-10">
                        {p.plans.map((plan, i) => {
                            const offer = OFFERS[plan.id as PlanId]
                            const href = offer.paymentLink ?? TRIAL_MAILTO
                            return (
                                <RevealBlock key={plan.id} delay={i * 0.1} className="flex">
                                <section className={`flex flex-1 flex-col rounded-[28px] p-8 lg:p-12 ${i === 0 ? "bg-[var(--l-tint)]" : "shadow-[inset_0_0_0_1px_var(--l-line)]"}`}>
                                    <div className="flex items-center justify-between gap-4">
                                        <h2 className="l-label text-[var(--l-ink-1)]">{plan.name}</h2>
                                        {i === 0 && <p className="l-label text-[var(--l-brand)]">{p.recommended}</p>}
                                    </div>
                                    <p className="mt-10 flex items-baseline gap-3">
                                        <span className="l-num text-[64px] leading-none tracking-[-0.035em] text-[var(--l-ink-1)]">{offer.price}</span>
                                        <span className="text-[14px] text-[var(--l-ink-3)]">{p.perYear}</span>
                                    </p>
                                    {!offer.custom && <p className="mt-2 text-[14px] text-[var(--l-ink-3)]">{plan.monthly}</p>}
                                    <p className="mt-6 l-body">{plan.desc}</p>
                                    <ul className="mt-6 space-y-3 text-[16px] leading-[1.6] text-[var(--l-ink-2)]">
                                        {plan.items.map((item) => (
                                            <li key={item} className="flex gap-3">
                                                <Check className="mt-[5px] h-4 w-4 shrink-0 text-[var(--l-brand)]" strokeWidth={1.5} />
                                                {item}
                                            </li>
                                        ))}
                                    </ul>
                                    <div className="mt-auto pt-8">
                                        {offer.paymentLink ? (
                                            <a href={href} className={`${i === 0 ? btnPrimary : btnSecondary} w-full h-13 px-5 text-[16px]`}>{p.buy}</a>
                                        ) : (
                                            <MailtoLink href={href} ripple={i === 0 ? { color: "oklch(1 0 0)" } : undefined} className={`${i === 0 ? btnPrimary : btnSecondary} w-full h-13 px-5 text-[16px]`}>{p.contact}</MailtoLink>
                                        )}
                                    </div>
                                </section>
                                </RevealBlock>
                            )
                        })}
                    </div>
                    {(OFFERS["on-premise"].paymentLink || OFFERS.hebergee.paymentLink) && (
                        <p className="mt-4 text-[13px] text-[var(--l-ink-3)]">{p.securePayment}</p>
                    )}

                    <div className="mt-32 lg:mt-48 grid lg:grid-cols-2 gap-16 lg:gap-20">
                        <section>
                            <h2 className="l-display text-[30px] leading-[1.15] tracking-[-0.02em]">{p.requirementsTitle}</h2>
                            <ul className="mt-6 space-y-3 text-[16px] leading-[1.6] text-[var(--l-ink-2)]">
                                {p.requirements.map((r) => (
                                    <li key={r} className="flex gap-3">
                                        <Check className="mt-[5px] h-4 w-4 shrink-0 text-[var(--l-brand)]" strokeWidth={1.5} />
                                        {r}
                                    </li>
                                ))}
                            </ul>
                        </section>
                        <section>
                            <h2 className="l-display text-[30px] leading-[1.15] tracking-[-0.02em]">{p.afterTitle}</h2>
                            <ol className="mt-6 space-y-6">
                                {p.after.map((s, i) => (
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
                    </div>

                    <div className="mt-24 flex flex-wrap items-center gap-x-3 gap-y-2 text-[14px] text-[var(--l-ink-3)]">
                        <span>{p.questions}</span>
                        <a href={`mailto:${CONTACT_EMAIL}`} className={`${navLink} underline underline-offset-4`}>{CONTACT_EMAIL}</a>
                        <CopyButton text={CONTACT_EMAIL} label="Copier" size="sm" />
                    </div>
                </div>
            </main>

            <CtaBand />
            <MarketingFooter />
        </div>
    )
}
