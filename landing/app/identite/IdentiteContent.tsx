"use client"

import { useState } from "react"
import { motion } from "motion/react"
import { Label, MarketingFooter, MarketingHeader, Title } from "@/components/Marketing"
import { CopyButton } from "@/components/CopyButton"
import { RevealBlock } from "@/components/Reveal"
import { RippleButton } from "@/components/magicui/ripple-button"
import { Safari } from "@/components/magicui/safari"
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { focusRing } from "@/lib/landing-ui"

// Étape 1 « designer » : l'identité posée sur une seule page, avant de l'appliquer partout.
// Chaque valeur affichée ici est la valeur réelle de globals.css (pas une maquette).

const PALETTE = [
    { name: "Accent", token: "--l-brand", value: "oklch(0.50 0.235 265)", use: "Bouton principal, mot clé du hero, liens actifs. Rien d'autre." },
    { name: "Encre", token: "--l-ink-1", value: "oklch(0.19 0.009 256)", use: "Titres et texte fort." },
    { name: "Gris texte", token: "--l-ink-2", value: "oklch(0.46 0.020 264)", use: "Paragraphes." },
    { name: "Gris discret", token: "--l-ink-3", value: "oklch(0.55 0.023 264)", use: "Légendes, mentions." },
    { name: "Filet", token: "--l-line", value: "oklch(0.19 0.009 256 / 0.09)", use: "Séparateurs, transparents sur tout fond." },
    { name: "Teinte", token: "--l-tint", value: "oklch(0.97 0.012 271)", use: "Une section sur trois au plus." },
    { name: "Fond", token: "--l-bg", value: "oklch(1 0 0)", use: "Blanc, partout ailleurs." },
]

const SCALE = [
    { cls: "l-display l-h1", label: "Titre principal", spec: "Schibsted Grotesk 500 · 56 → 72 px sur ordinateur, 44 px sur téléphone · interligne 1.06 · −0.035em", sample: "Le ticket arrive, la réponse est prête." },
    { cls: "l-display l-h2", label: "Titre de section", spec: "Schibsted Grotesk 400/600 · clamp 34 → 52 px · interligne 1.08 · −0.028em", sample: "Le logiciel prépare. Votre technicien décide." },
    { cls: "l-h3", label: "Intertitre", spec: "Instrument Sans 600 · 18 px · interligne 1.4", sample: "Pas de réponse inventée" },
    { cls: "l-lead", label: "Chapeau", spec: "Instrument Sans 400 · 18 → 20 px · interligne 1.6 · 60 caractères max", sample: "Tiqia lit les nouveaux tickets et prépare la réponse quand votre documentation couvre la demande." },
    { cls: "l-body", label: "Texte", spec: "Instrument Sans 400 · 17 px · interligne 1.6 · 62 caractères max", sample: "Si la documentation ne couvre pas le sujet, Tiqia ne propose rien. Le technicien garde toujours la main." },
    { cls: "l-small", label: "Légende", spec: "Instrument Sans 400 · 14 px", sample: "Prix hors taxes. Maintenance et mises à jour incluses." },
]

const SPACING = [
    { name: "Entre deux sections", value: "96 → 208 px", px: 208 },
    { name: "Titre → contenu", value: "64 → 80 px", px: 80 },
    { name: "Entre deux blocs", value: "32 px", px: 32 },
    { name: "Titre → texte", value: "12 px", px: 12 },
]

function Spec({ children }: { children: React.ReactNode }) {
    return <p className="l-mono text-[12px] leading-[1.5] text-[var(--l-ink-3)]">{children}</p>
}

function Block({ id, label, title, children }: { id: string; label: string; title: { light: string; strong: string }; children: React.ReactNode }) {
    return (
        <section id={id} className="l-section px-6 md:px-8 border-t border-[var(--l-line)]">
            <div className="max-w-[1160px] mx-auto">
                <Label>{label}</Label>
                <Title light={title.light} strong={title.strong} className="mt-6 max-w-[20ch]" />
                <div className="mt-16 lg:mt-20">{children}</div>
            </div>
        </section>
    )
}

// Onglets : Radix (via shadcn/ui) pour l'accessibilité, indicateur qui glisse avec Motion
// (moteur d'animation de Magic UI, layoutId partagé).
function SlidingTabs() {
    const [value, setValue] = useState("glpi")
    const tabs = [
        { id: "glpi", label: "GLPI", src: "/capture-glpi.webp" },
        { id: "jsm", label: "Jira Service Management", src: "/capture-jsm.webp" },
    ]
    return (
        <Tabs value={value} onValueChange={setValue} className="gap-8">
            <TabsList className="h-auto rounded-full bg-[var(--l-raised)] p-1 shadow-[inset_0_0_0_1px_var(--l-line)]">
                {tabs.map((t) => (
                    <TabsTrigger
                        key={t.id}
                        value={t.id}
                        className={`relative min-h-11 flex-none rounded-full px-5 text-[15px] font-medium text-[var(--l-ink-3)] data-[state=active]:bg-transparent data-[state=active]:text-[var(--l-ink-1)] data-[state=active]:shadow-none ${focusRing}`}
                    >
                        {value === t.id && (
                            <motion.span
                                layoutId="tab-indicator"
                                transition={{ type: "spring", stiffness: 420, damping: 34 }}
                                className="absolute inset-0 rounded-full bg-white shadow-[0_0_0_1px_var(--l-line),0_2px_6px_-2px_oklch(0.19_0.009_255.6/0.18)]"
                            />
                        )}
                        <span className="relative z-10">{t.label}</span>
                    </TabsTrigger>
                ))}
            </TabsList>
            {tabs.map((t) => (
                <TabsContent key={t.id} value={t.id} forceMount className="data-[state=inactive]:hidden">
                    <Safari url="support.votre-organisation.fr" imageSrc={t.src} mode="simple" className="drop-shadow-[0_24px_40px_oklch(0.19_0.009_255.6/0.16)]" />
                </TabsContent>
            ))}
        </Tabs>
    )
}

export default function IdentiteContent() {
    return (
        <div className="landing min-h-dvh flex flex-col">
            <MarketingHeader />
            <main id="contenu" tabIndex={-1} className="outline-none flex-1">
                <section className="px-6 md:px-8 pt-20 pb-24 md:pt-28 lg:pt-40 lg:pb-32">
                    <div className="max-w-[1160px] mx-auto">
                        <Label>Identité visuelle · page de test</Label>
                        <Title as="h1" size="hero" light="Une couleur, deux polices," strong="beaucoup de blanc." accent className="mt-8 max-w-[14ch]" />
                        <p className="l-lead mt-10">
                            Tout ce que montre cette page est la valeur réelle utilisée par le site. Elle sert à valider l&apos;identité avant de l&apos;appliquer à chaque page.
                        </p>
                    </div>
                </section>

                <Block id="typo" label="1. Typographie" title={{ light: "Deux familles.", strong: "Une échelle nette." }}>
                    <div className="grid lg:grid-cols-12 gap-x-12 gap-y-6 pb-12">
                        <div className="lg:col-span-6">
                            <p className="l-display text-[88px] leading-none tracking-[-0.04em] font-medium">Aa</p>
                            <p className="l-h3 mt-4">Schibsted Grotesk</p>
                            <Spec>Titres et chiffres · 400, 500, 600 · aucun italique</Spec>
                        </div>
                        <div className="lg:col-span-6">
                            <p className="text-[88px] leading-none tracking-[-0.02em]">Aa</p>
                            <p className="l-h3 mt-4">Instrument Sans</p>
                            <Spec>Texte, boutons, interface · 400, 500, 600 · 2 fichiers, 75 Ko au total</Spec>
                        </div>
                    </div>
                    <ul>
                        {SCALE.map((s) => (
                            <li key={s.label} className="grid lg:grid-cols-12 gap-x-12 gap-y-3 border-t border-[var(--l-line)] py-10">
                                <div className="lg:col-span-3">
                                    <p className="l-h3">{s.label}</p>
                                    <Spec>{s.spec}</Spec>
                                </div>
                                <p className={`lg:col-span-9 ${s.cls}`}>{s.sample}</p>
                            </li>
                        ))}
                    </ul>
                </Block>

                <Block id="palette" label="2. Palette" title={{ light: "Une seule couleur.", strong: "Le reste en encre et en blanc." }}>
                    <ul className="grid sm:grid-cols-2 lg:grid-cols-4 gap-x-8 gap-y-12">
                        {PALETTE.map((c) => (
                            <li key={c.token}>
                                <div className="h-28 rounded-[18px] shadow-[inset_0_0_0_1px_var(--l-line)]" style={{ background: `var(${c.token})` }} />
                                <p className="l-h3 mt-5">{c.name}</p>
                                <Spec>{c.value}</Spec>
                                <p className="l-small mt-2">{c.use}</p>
                            </li>
                        ))}
                    </ul>
                </Block>

                <Block id="espace" label="3. Grille et espace" title={{ light: "Le vide est assumé.", strong: "Il fait la hiérarchie." }}>
                    <p className="l-body">Grille de 1160 px alignée sur le logo, 12 colonnes, marges de 24 px sur mobile et 32 px au-delà. Tout commence sur la même ligne verticale.</p>
                    <ul className="mt-14 space-y-8">
                        {SPACING.map((s) => (
                            <li key={s.name} className="grid grid-cols-12 items-center gap-6">
                                <p className="col-span-12 sm:col-span-4 l-h3">{s.name}<span className="block l-small font-normal">{s.value}</span></p>
                                <div className="col-span-12 sm:col-span-8 h-3 rounded-full bg-[var(--l-tint)]">
                                    <div className="h-3 rounded-full bg-[var(--l-brand)]" style={{ width: `${(s.px / 208) * 100}%` }} />
                                </div>
                            </li>
                        ))}
                    </ul>
                </Block>

                <Block id="rayons" label="4. Rayons et bordures" title={{ light: "Rayons imbriqués.", strong: "Bordures qui se fondent." }}>
                    <div className="grid lg:grid-cols-2 gap-12 items-center">
                        <div className="l-frame">
                            <div className="l-frame-inner">
                                <div className="h-56 grid place-items-center px-6 text-center">
                                    <Spec>intérieur 12 px = extérieur 22 px − marge 10 px</Spec>
                                </div>
                            </div>
                        </div>
                        <div>
                            <p className="l-body">Le cadre extérieur fait 22 px de rayon, la marge 10 px, la capture 12 px. Les rayons restent parallèles, rien ne paraît « collé ».</p>
                            <p className="l-body mt-6">Les bordures sont l&apos;encre à 9 % d&apos;opacité. Sur blanc comme sur la teinte, elles se lisent sans jamais trancher.</p>
                        </div>
                    </div>
                </Block>

                <Block id="composants" label="5. Composants de la librairie" title={{ light: "Magic UI et shadcn/ui.", strong: "Rien de codé à la va-vite." }}>
                    <div className="grid lg:grid-cols-12 gap-x-12 gap-y-20">
                        <div className="lg:col-span-5">
                            <p className="l-h3">Bouton principal</p>
                            <Spec>Magic UI · Ripple Button (onde physique au clic)</Spec>
                            <RippleButton rippleColor="oklch(1 0 0)" className={`mt-6 h-13 rounded-full border-0 bg-[var(--l-brand)] px-8 text-[16px] font-medium text-white hover:bg-[var(--l-brand-hover)] ${focusRing}`}>
                                Essai gratuit de 14 jours
                            </RippleButton>
                            <p className="l-h3 mt-14">Copier, avec confirmation</p>
                            <Spec>Coche tracée, fondu flouté, impulsion de succès</Spec>
                            <div className="mt-6"><CopyButton text="contact@tiqia.fr" label="Copier l'adresse" /></div>
                        </div>
                        <div className="lg:col-span-7">
                            <p className="l-h3">Questions fréquentes</p>
                            <Spec>shadcn/ui · Accordion (Radix), ouverture animée à la hauteur réelle</Spec>
                            <Accordion type="single" collapsible defaultValue="q1" className="mt-6 border-t border-[var(--l-line)]">
                                {[
                                    { v: "q1", q: "Faut-il un abonnement GLPI Network ?", a: "Non. Tiqia fonctionne avec GLPI communautaire, la version gratuite." },
                                    { v: "q2", q: "Le logiciel répond-il seul aux utilisateurs ?", a: "Jamais. La suggestion arrive en note privée, le technicien relit et envoie." },
                                ].map((f) => (
                                    <AccordionItem key={f.v} value={f.v} className="border-[var(--l-line)]">
                                        <AccordionTrigger className={`py-7 text-[19px] font-medium leading-[1.35] hover:no-underline ${focusRing}`}>{f.q}</AccordionTrigger>
                                        <AccordionContent className="l-body pb-8">{f.a}</AccordionContent>
                                    </AccordionItem>
                                ))}
                            </Accordion>
                        </div>
                        <div className="lg:col-span-12">
                            <p className="l-h3">Capture produit dans un navigateur, onglets glissants</p>
                            <Spec>Magic UI · Safari + Blur Fade · shadcn/ui Tabs (Radix) avec indicateur Motion</Spec>
                            <RevealBlock className="mt-8">
                                <SlidingTabs />
                            </RevealBlock>
                        </div>
                    </div>
                </Block>
            </main>
            <MarketingFooter />
        </div>
    )
}
