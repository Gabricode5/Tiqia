"use client"

import { useLayoutEffect, useRef, useState } from "react"
import Image from "next/image"
import { focusRing } from "@/lib/landing-ui"

// Onglets glissants (skill design, lot 2) : la même suggestion Tiqia vue dans GLPI puis dans
// Jira Service Management. L'indicateur glisse sous l'onglet actif ; les deux captures sont
// superposées dans la même cellule, la hauteur ne saute donc pas au changement d'onglet.
// Clavier conforme au motif ARIA « tabs » (flèches, Début, Fin).

const TABS = [
    {
        id: "glpi",
        label: "GLPI",
        src: "/capture-glpi.webp",
        width: 1405,
        height: 855,
        alt: "Ticket GLPI avec une réponse préparée par Tiqia en note privée, en attente de validation par le technicien",
        caption: "GLPI, y compris la version communautaire gratuite. La suggestion arrive en note privée, marquée à valider.",
    },
    {
        id: "jsm",
        label: "Jira Service Management",
        src: "/capture-jsm.webp",
        width: 1600,
        height: 946,
        alt: "Demande Jira Service Management avec une suggestion de réponse Tiqia en note interne",
        caption: "Jira Service Management, version Cloud. Même principe, en note interne.",
    },
] as const

export function ProductTabs() {
    const [active, setActive] = useState(0)
    const tabRefs = useRef<(HTMLButtonElement | null)[]>([])
    const [indicator, setIndicator] = useState({ x: 0, w: 0 })

    useLayoutEffect(() => {
        const measure = () => {
            const el = tabRefs.current[active]
            if (el) setIndicator({ x: el.offsetLeft, w: el.offsetWidth })
        }
        measure()
        window.addEventListener("resize", measure)
        return () => window.removeEventListener("resize", measure)
    }, [active])

    const onKeyDown = (e: React.KeyboardEvent) => {
        const last = TABS.length - 1
        const next =
            e.key === "ArrowRight" ? (active === last ? 0 : active + 1)
            : e.key === "ArrowLeft" ? (active === 0 ? last : active - 1)
            : e.key === "Home" ? 0
            : e.key === "End" ? last
            : null
        if (next === null) return
        e.preventDefault()
        setActive(next)
        tabRefs.current[next]?.focus()
    }

    return (
        <div>
            <div role="tablist" aria-label="Outil de support" onKeyDown={onKeyDown} className="relative inline-flex rounded-full bg-[var(--l-raised)] p-1 shadow-[inset_0_0_0_1px_var(--l-line)]">
                <span
                    aria-hidden
                    className="l-tabs-indicator absolute left-0 top-1 bottom-1 rounded-full bg-white shadow-[0_0_0_1px_var(--l-line),0_2px_6px_-2px_oklch(0.19_0.009_255.6/0.18)]"
                    style={{ width: indicator.w, transform: `translateX(${indicator.x}px)` }}
                />
                {TABS.map((t, i) => (
                    <button
                        key={t.id}
                        ref={(el) => { tabRefs.current[i] = el }}
                        id={`tab-${t.id}`}
                        role="tab"
                        type="button"
                        aria-selected={active === i}
                        aria-controls={`panel-${t.id}`}
                        tabIndex={active === i ? 0 : -1}
                        onClick={() => setActive(i)}
                        className={`relative z-10 min-h-11 rounded-full px-5 text-[15px] font-medium transition-colors duration-200 ${active === i ? "text-[var(--l-ink-1)]" : "text-[var(--l-ink-3)] hover:text-[var(--l-ink-1)]"} ${focusRing}`}
                    >
                        {t.label}
                    </button>
                ))}
            </div>

            <div className="l-tab-panels mt-8">
                {TABS.map((t, i) => (
                    <figure
                        key={t.id}
                        id={`panel-${t.id}`}
                        role="tabpanel"
                        aria-labelledby={`tab-${t.id}`}
                        aria-hidden={active !== i}
                        inert={active !== i}
                        className="self-start"
                    >
                        <div className="l-frame">
                            <Image src={t.src} alt={t.alt} width={t.width} height={t.height} priority={i === 0} className="w-full h-auto" />
                        </div>
                        <figcaption className="l-small mt-5 max-w-[60ch]">{t.caption}</figcaption>
                    </figure>
                ))}
            </div>
        </div>
    )
}
