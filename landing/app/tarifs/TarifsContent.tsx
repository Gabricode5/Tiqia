"use client"

import { Check } from "lucide-react"
import { CtaBand, Label, MarketingFooter, MarketingHeader, Title } from "@/components/Marketing"
import { CopyButton } from "@/components/CopyButton"
import { MailtoLink } from "@/components/MailtoLink"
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

            <main id="contenu" tabIndex={-1} className="outline-none flex-1 px-6 md:px-8 pt-16 pb-20 lg:pt-24 lg:pb-28">
                <div className="max-w-[1160px] mx-auto">
                    <Label>{p.eyebrow}</Label>
                    <Title as="h1" light={titleLight} strong={titleStrong} className="mt-5 max-w-[44rem] text-[38px] leading-[1.1] lg:text-[52px]" />
                    <p className="mt-6 max-w-[42rem] text-[17px] leading-[29px] text-[var(--l-ink-3)]">{p.subtitle}</p>

                    <div className="mt-14 grid md:grid-cols-2 gap-6">
                        {p.plans.map((plan, i) => {
                            const offer = OFFERS[plan.id as PlanId]
                            const href = offer.paymentLink ?? TRIAL_MAILTO
                            return (
                                <section key={plan.id} className={`flex flex-col rounded-[14px] p-8 ${i === 0 ? "border-2 border-[var(--l-brand)] bg-[var(--l-tint)]" : "border border-[var(--l-line)] bg-white"}`}>
                                    <div className="flex items-center justify-between gap-4">
                                        <h2 className="l-label text-[var(--l-ink-1)]">{plan.name}</h2>
                                        {i === 0 && <p className="l-label text-[var(--l-brand)]">{p.recommended}</p>}
                                    </div>
                                    <p className="mt-6 flex items-baseline gap-2">
                                        <span className="l-display text-[52px] leading-none font-normal text-[var(--l-brand)]">{offer.price}</span>
                                        <span className="text-[14px] text-[var(--l-ink-3)]">{p.perYear}</span>
                                    </p>
                                    {!offer.custom && <p className="mt-2 text-[14px] text-[var(--l-ink-3)]">{plan.monthly}</p>}
                                    <p className="mt-6 text-[15px] leading-[25px] text-[var(--l-ink-3)]">{plan.desc}</p>
                                    <ul className="mt-6 space-y-3 text-[14px] leading-[22px] text-[var(--l-ink-3)]">
                                        {plan.items.map((item) => (
                                            <li key={item} className="flex gap-3">
                                                <Check className="mt-[3px] h-4 w-4 shrink-0 text-[var(--l-ink-3)]" strokeWidth={1.5} />
                                                {item}
                                            </li>
                                        ))}
                                    </ul>
                                    <div className="mt-auto pt-8">
                                        {offer.paymentLink ? (
                                            <a href={href} className={`${i === 0 ? btnPrimary : btnSecondary} w-full h-12 px-5 text-[15px]`}>{p.buy}</a>
                                        ) : (
                                            <MailtoLink href={href} className={`${i === 0 ? btnPrimary : btnSecondary} w-full h-12 px-5 text-[15px]`}>{p.contact}</MailtoLink>
                                        )}
                                    </div>
                                </section>
                            )
                        })}
                    </div>
                    {(OFFERS["on-premise"].paymentLink || OFFERS.hebergee.paymentLink) && (
                        <p className="mt-4 text-[13px] text-[var(--l-ink-3)]">{p.securePayment}</p>
                    )}

                    <div className="mt-20 grid lg:grid-cols-2 gap-12 lg:gap-16 border-t border-[var(--l-line)] pt-12">
                        <section>
                            <h2 className="text-[20px] leading-[28px] font-medium">{p.requirementsTitle}</h2>
                            <ul className="mt-6 space-y-3 text-[14px] leading-[22px] text-[var(--l-ink-3)]">
                                {p.requirements.map((r) => (
                                    <li key={r} className="flex gap-3">
                                        <Check className="mt-[3px] h-4 w-4 shrink-0 text-[var(--l-ink-3)]" strokeWidth={1.5} />
                                        {r}
                                    </li>
                                ))}
                            </ul>
                        </section>
                        <section>
                            <h2 className="text-[20px] leading-[28px] font-medium">{p.afterTitle}</h2>
                            <ol className="mt-6 space-y-6">
                                {p.after.map((s, i) => (
                                    <li key={s.title} className="flex gap-4">
                                        <span className="l-mono pt-[2px] text-[12px] text-[var(--l-ink-3)]">{String(i + 1).padStart(2, "0")}</span>
                                        <div>
                                            <h3 className="text-[15px] leading-[22px] font-medium">{s.title}</h3>
                                            <p className="mt-1 text-[14px] leading-[22px] text-[var(--l-ink-3)]">{s.desc}</p>
                                        </div>
                                    </li>
                                ))}
                            </ol>
                        </section>
                    </div>

                    <div className="mt-16 flex flex-wrap items-center gap-x-3 gap-y-2 text-[14px] text-[var(--l-ink-3)]">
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
