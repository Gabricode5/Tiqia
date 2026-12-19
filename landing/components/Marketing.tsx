"use client"

import { useEffect, useRef, useState } from "react"
import Image from "next/image"
import Link from "next/link"
import { usePathname } from "next/navigation"
import { Menu, X } from "lucide-react"
import { MailtoLink } from "@/components/MailtoLink"
import { BRAND_NAME } from "@/lib/brand"
import { btnBase, btnPrimary, focusRing, navLink } from "@/lib/landing-ui"
import { TRIAL_MAILTO } from "@/lib/offers"

// Briques communes des pages marketing (accueil, tarifs, faq, comparatif), charte plaquette v11.

const NAV = [
    { href: "/#fonctionnement", label: "Comment ça marche" },
    { href: "/#confiance", label: "Sécurité" },
    { href: "/tarifs", label: "Tarifs" },
    { href: "/faq", label: "FAQ" },
]

const FOOTER_LINKS = [
    { href: "/tarifs", label: "Tarifs" },
    { href: "/faq", label: "FAQ" },
    { href: "/tiqia-vs-glpi-ai", label: "Tiqia ou GLPI AI" },
    { href: "/telecharger", label: "Télécharger" },
    { href: "/mentions-legales", label: "Mentions légales" },
    { href: "/politique-confidentialite", label: "Confidentialité" },
    { href: "/cgv", label: "CGV" },
]

export const CONTAINER = "max-w-[1160px] mx-auto"

export function Label({ children, className = "", muted = false }: { children: React.ReactNode; className?: string; muted?: boolean }) {
    return <p className={`l-label ${muted ? "text-[var(--l-ink-3)]" : "text-[var(--l-brand)]"} ${className}`}>{children}</p>
}

// Titre de la charte : Newsreader 400, mot clé en 500 italique (et en bleu si accent).
export function Title({ light, strong, accent = false, as: Tag = "h2", className = "" }: { light: string; strong: string; accent?: boolean; as?: "h1" | "h2"; className?: string }) {
    return (
        <Tag className={`l-display font-normal text-balance text-[var(--l-ink-1)] ${className}`}>
            {light}{" "}
            <span className={`font-medium italic ${accent ? "text-[var(--l-brand)]" : ""}`}>{strong}</span>
        </Tag>
    )
}

// Lien d'évitement : premier élément focusable de chaque page, renvoie vers <main id="contenu">.
export function SkipLink() {
    return <a href="#contenu" className="l-skip">Aller au contenu</a>
}

export function MarketingHeader() {
    const [open, setOpen] = useState(false)
    const pathname = usePathname()
    const toggleRef = useRef<HTMLButtonElement>(null)

    // Échap ferme le menu et rend le focus au bouton qui l'a ouvert.
    useEffect(() => {
        if (!open) return
        const onKey = (e: KeyboardEvent) => {
            if (e.key === "Escape") {
                setOpen(false)
                toggleRef.current?.focus()
            }
        }
        window.addEventListener("keydown", onKey)
        return () => window.removeEventListener("keydown", onKey)
    }, [open])

    const isCurrent = (href: string) => !href.includes("#") && pathname === href

    return (
        <>
            <SkipLink />
            <header className="sticky top-0 z-50 border-b border-[var(--l-line)] bg-white/90 backdrop-blur-sm px-6 md:px-8">
                <div className={`${CONTAINER} h-16 flex items-center justify-between gap-6`}>
                    <Link href="/" className={`inline-flex items-center min-h-11 rounded-[6px] ${focusRing}`}>
                        <Image src="/logo-Tiqia-noir.png" alt={`${BRAND_NAME}, accueil`} width={77} height={32} className="h-7 w-auto" priority />
                    </Link>
                    <nav aria-label="Navigation principale" className="hidden md:flex items-center gap-8 text-[14px]">
                        {NAV.map((a) => (
                            <Link
                                key={a.href}
                                href={a.href}
                                aria-current={isCurrent(a.href) ? "page" : undefined}
                                className={`${navLink} aria-[current=page]:text-[var(--l-ink-1)] aria-[current=page]:font-medium`}
                            >
                                {a.label}
                            </Link>
                        ))}
                    </nav>
                    <div className="flex items-center gap-2">
                        <MailtoLink href={TRIAL_MAILTO} className={`${btnPrimary} h-11 px-5 text-[14px]`}>
                            <span className="sm:hidden">Essai gratuit</span>
                            <span className="hidden sm:inline">Essai gratuit 14 jours</span>
                        </MailtoLink>
                        <button
                            ref={toggleRef}
                            type="button"
                            onClick={() => setOpen((v) => !v)}
                            aria-expanded={open}
                            aria-controls="menu-mobile"
                            aria-label={open ? "Fermer le menu" : "Ouvrir le menu"}
                            className={`md:hidden inline-flex items-center justify-center h-11 w-11 rounded-[10px] text-[var(--l-ink-1)] hover:bg-[var(--l-tint)] ${focusRing}`}
                        >
                            {open ? <X className="h-5 w-5" strokeWidth={1.5} /> : <Menu className="h-5 w-5" strokeWidth={1.5} />}
                        </button>
                    </div>
                </div>
                {open && (
                    <nav id="menu-mobile" aria-label="Navigation principale" className="l-menu md:hidden -mx-6 border-t border-[var(--l-line)] bg-white px-6 py-2 flex flex-col text-[16px]">
                        {NAV.map((a) => (
                            <Link
                                key={a.href}
                                href={a.href}
                                onClick={() => setOpen(false)}
                                aria-current={isCurrent(a.href) ? "page" : undefined}
                                className={`${navLink} flex items-center min-h-11 py-1 aria-[current=page]:text-[var(--l-ink-1)] aria-[current=page]:font-medium`}
                            >
                                {a.label}
                            </Link>
                        ))}
                    </nav>
                )}
            </header>
        </>
    )
}

export function CtaBand() {
    return (
        <section className="px-6 md:px-8 pb-20 lg:pb-28">
            <div className="max-w-[1160px] mx-auto rounded-[18px] bg-[var(--l-brand)] px-8 py-12 md:px-14 md:py-14 flex flex-col lg:flex-row lg:items-center justify-between gap-8">
                <div>
                    <h2 className="l-display text-[30px] lg:text-[38px] leading-[1.15] font-normal text-white">
                        Essayez Tiqia 14 jours, <span className="font-medium italic">gratuitement.</span>
                    </h2>
                    <p className="mt-3 text-[16px] text-white/80">Sur vos propres tickets, sans engagement.</p>
                </div>
                <MailtoLink href={TRIAL_MAILTO} className={`${btnBase} shrink-0 self-start lg:self-auto h-12 px-7 text-[15px] bg-white text-[var(--l-brand)] hover:bg-[var(--l-tint)] focus-visible:ring-white focus-visible:ring-offset-[var(--l-brand)]`}>
                    Démarrer l&apos;essai gratuit
                </MailtoLink>
            </div>
        </section>
    )
}

export function MarketingFooter() {
    return (
        <footer className="mt-auto border-t border-[var(--l-line)] px-6 md:px-8 py-10">
            <div className={`${CONTAINER} flex flex-col md:flex-row md:items-center justify-between gap-6 text-[13px] text-[var(--l-ink-3)]`}>
                <div className="flex items-center gap-4">
                    <Image src="/logo-Tiqia-noir.png" alt={BRAND_NAME} width={58} height={24} className="h-5 w-auto" />
                    <span>Logiciel pour le support informatique</span>
                </div>
                <nav aria-label="Pied de page" className="flex flex-wrap items-center gap-x-5">
                    {FOOTER_LINKS.map((l) => <Link key={l.href} href={l.href} className={`${navLink} inline-flex items-center min-h-11 md:min-h-0 md:py-1`}>{l.label}</Link>)}
                </nav>
            </div>
        </footer>
    )
}
