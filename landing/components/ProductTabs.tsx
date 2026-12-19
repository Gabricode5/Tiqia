"use client"

import { useRef, useState } from "react"
import { motion, useReducedMotion, useScroll, useTransform } from "motion/react"
import { Safari } from "@/components/magicui/safari"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { focusRing } from "@/lib/landing-ui"

// La même suggestion Tiqia vue dans GLPI puis dans Jira Service Management.
// Librairie : onglets shadcn/ui (Radix, clavier ARIA complet), indicateur qui glisse avec
// Motion (layoutId, ressort), capture dans le cadre navigateur Magic UI « Safari ».
// Parallaxe légère : la capture remonte de 40 px au défilement, coupée si mouvement réduit.

const TABS = [
    {
        id: "glpi",
        label: "GLPI",
        src: "/capture-glpi.webp",
        alt: "Ticket GLPI avec une réponse préparée par Tiqia en note privée, en attente de validation par le technicien",
        caption: "GLPI, y compris la version communautaire gratuite. La suggestion arrive en note privée, marquée à valider.",
    },
    {
        id: "jsm",
        label: "Jira Service Management",
        src: "/capture-jsm.webp",
        alt: "Demande Jira Service Management avec une suggestion de réponse Tiqia en note interne",
        caption: "Jira Service Management, version Cloud. Même principe, en note interne.",
    },
] as const

export function ProductTabs({ parallax = false }: { parallax?: boolean }) {
    const [value, setValue] = useState<string>(TABS[0].id)
    const frame = useRef<HTMLDivElement>(null)
    const reduce = useReducedMotion()
    const { scrollYProgress } = useScroll({ target: frame, offset: ["start end", "end start"] })
    const y = useTransform(scrollYProgress, [0, 1], parallax && !reduce ? [24, -40] : [0, 0])

    return (
        <Tabs value={value} onValueChange={setValue} className="gap-8">
            <TabsList aria-label="Outil de support" className="h-auto self-start rounded-full bg-[var(--l-raised)] p-1 shadow-[inset_0_0_0_1px_var(--l-line)]">
                {TABS.map((t) => (
                    <TabsTrigger
                        key={t.id}
                        value={t.id}
                        className={`relative min-h-11 flex-none rounded-full border-0 px-5 text-[15px] font-medium text-[var(--l-ink-3)] hover:text-[var(--l-ink-1)] data-[state=active]:bg-transparent data-[state=active]:text-[var(--l-ink-1)] data-[state=active]:shadow-none ${focusRing}`}
                    >
                        {value === t.id && (
                            <motion.span
                                layoutId="product-tab-indicator"
                                transition={{ type: "spring", stiffness: 420, damping: 34 }}
                                className="absolute inset-0 rounded-full bg-white shadow-[0_0_0_1px_var(--l-line),0_2px_6px_-2px_oklch(0.19_0.009_255.6/0.18)]"
                            />
                        )}
                        <span className="relative z-10">{t.label}</span>
                    </TabsTrigger>
                ))}
            </TabsList>

            <div ref={frame}>
                <motion.div style={{ y }}>
                    {/* Panneaux superposés dans la même cellule : la hauteur ne saute pas au changement. */}
                    <div className="grid [&>*]:[grid-area:1/1]">
                        {TABS.map((t) => (
                            <TabsContent
                                key={t.id}
                                value={t.id}
                                forceMount
                                className="transition-opacity duration-300 data-[state=inactive]:pointer-events-none data-[state=inactive]:opacity-0"
                                inert={value !== t.id}
                            >
                                <figure>
                                    {/* Safari met l'image en alt vide : le texte alternatif est porté par le cadre. */}
                                    <div role="img" aria-label={t.alt}>
                                        <Safari
                                            url="support.votre-organisation.fr"
                                            imageSrc={t.src}
                                            mode="simple"
                                            className="drop-shadow-[0_24px_40px_oklch(0.19_0.009_255.6/0.14)]"
                                        />
                                    </div>
                                    <figcaption className="l-small mt-5 max-w-[60ch]">{t.caption}</figcaption>
                                </figure>
                            </TabsContent>
                        ))}
                    </div>
                </motion.div>
            </div>
        </Tabs>
    )
}
