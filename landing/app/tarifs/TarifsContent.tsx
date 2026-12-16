"use client"

import { Check } from "lucide-react"
import { SiteHeader } from "@/components/SiteHeader"
import { useLocale } from "@/lib/i18n/LocaleContext"
import { btnPrimary, btnSecondary, navLink } from "@/lib/landing-ui"
import { CONTACT_EMAIL, OFFERS, orderMailto, type PlanId } from "@/lib/offers"

export default function TarifsContent() {
    const { messages: t } = useLocale()
    const p = t.landing.pricing

    return (
        <div className="landing force-light min-h-screen flex flex-col">
            <SiteHeader />

            <main className="flex-1 px-6 md:px-8 pt-16 pb-20 lg:pt-24 lg:pb-28">
                <div className="max-w-[1200px] mx-auto">
                    <p className="l-mono text-[12px] text-[var(--l-ink-3)]">{p.eyebrow}</p>
                    <h1 className="mt-3 max-w-[44rem] text-[36px] leading-[1.1] lg:text-[44px] font-medium tracking-[-0.03em]">{p.title}</h1>
                    <p className="mt-5 max-w-[40rem] text-[17px] leading-[27px] text-[var(--l-ink-2)]">{p.subtitle}</p>

                    <div className="mt-14 grid md:grid-cols-2 gap-6">
                        {p.plans.map((plan, i) => {
                            const offer = OFFERS[plan.id as PlanId]
                            const href = offer.paymentLink ?? orderMailto(plan.name)
                            return (
                                <section key={plan.id} className="flex flex-col rounded-[16px] border border-[var(--l-line)] bg-[var(--l-card)] p-8">
                                    <h2 className="text-[20px] leading-[28px] font-medium">{plan.name}</h2>
                                    <p className="mt-2 text-[14px] leading-[22px] text-[var(--l-ink-2)]">{plan.desc}</p>
                                    <p className="mt-6 flex items-baseline gap-2">
                                        <span className="text-[28px] leading-[36px] font-medium tracking-[-0.02em]">{offer.price ?? p.onQuote}</span>
                                        {offer.price && <span className="text-[14px] text-[var(--l-ink-3)]">{p.perYear}</span>}
                                    </p>
                                    <ul className="mt-6 space-y-3 text-[14px] leading-[22px] text-[var(--l-ink-2)]">
                                        {plan.items.map((item) => (
                                            <li key={item} className="flex gap-3">
                                                <Check className="mt-[3px] h-4 w-4 shrink-0 text-[var(--l-ink-3)]" strokeWidth={1.5} />
                                                {item}
                                            </li>
                                        ))}
                                    </ul>
                                    <div className="mt-auto pt-8">
                                        <a href={href} className={`${i === 0 ? btnPrimary : btnSecondary} w-full h-12 px-5 text-[15px]`}>
                                            {offer.paymentLink ? p.buy : p.contact}
                                        </a>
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
                            <ul className="mt-6 space-y-3 text-[14px] leading-[22px] text-[var(--l-ink-2)]">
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
                                            <p className="mt-1 text-[14px] leading-[22px] text-[var(--l-ink-2)]">{s.desc}</p>
                                        </div>
                                    </li>
                                ))}
                            </ol>
                        </section>
                    </div>

                    <p className="mt-16 text-[14px] text-[var(--l-ink-2)]">
                        {p.questions}{" "}
                        <a href={`mailto:${CONTACT_EMAIL}`} className={`${navLink} underline underline-offset-4`}>{CONTACT_EMAIL}</a>
                    </p>
                </div>
            </main>
        </div>
    )
}
