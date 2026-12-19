"use client"

import { useState } from "react"
import Image from "next/image"
import Link from "next/link"
import { Menu, X } from "lucide-react"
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

// Titre de la charte : graisse 300, mot clé en 600 (et en bleu si accent).
export function Title({ light, strong, accent = false, as: Tag = "h2", className = "" }: { light: string; strong: string; accent?: boolean; as?: "h1" | "h2"; className?: string }) {
    return (
        <Tag className={`font-light tracking-[-0.02em] text-balance text-[var(--l-ink-1)] ${className}`}>
            {light}{" "}
            <span className={`font-semibold ${accent ? "text-[var(--l-brand)]" : ""}`}>{strong}</span>
        </Tag>
    )
}

export function MarketingHeader() {
    const [open, setOpen] = useState(false)
    return (
        <header className="sticky top-0 z-50 border-b border-[var(--l-line)] bg-white/90 backdrop-blur-sm px-6 md:px-8">
            <div className={`${CONTAINER} h-16 flex items-center justify-between gap-6`}>
                <Link href="/" className={`rounded-[6px] ${focusRing}`}>
                    <Image src="/logo-Tiqia-noir.png" alt={BRAND_NAME} width={77} height={32} className="h-7 w-auto" priority />
                </Link>
                <nav className="hidden md:flex items-center gap-8 text-[14px]">
                    {NAV.map((a) => <Link key={a.href} href={a.href} className={navLink}>{a.label}</Link>)}
                </nav>
                <div className="flex items-center gap-2">
                    <a href={TRIAL_MAILTO} className={`${btnPrimary} h-10 px-5 text-[14px]`}>
                        <span className="sm:hidden">Essai gratuit</span>
                        <span className="hidden sm:inline">Essai gratuit 14 jours</span>
                    </a>
                    <button
                        type="button"
                        onClick={() => setOpen((v) => !v)}
                        aria-expanded={open}
                        aria-controls="menu-mobile"
                        aria-label={open ? "Fermer le menu" : "Ouvrir le menu"}
                        className={`md:hidden inline-flex items-center justify-center h-11 w-11 rounded-[8px] text-[var(--l-ink-1)] hover:bg-[var(--l-tint)] ${focusRing}`}
                    >
                        {open ? <X className="h-5 w-5" strokeWidth={1.5} /> : <Menu className="h-5 w-5" strokeWidth={1.5} />}
                    </button>
                </div>
            </div>
            {open && (
                <nav id="menu-mobile" className="md:hidden border-t border-[var(--l-line)] bg-white py-3 flex flex-col text-[15px]">
                    {NAV.map((a) => (
                        <Link key={a.href} href={a.href} onClick={() => setOpen(false)} className={`${navLink} py-2.5`}>{a.label}</Link>
                    ))}
                </nav>
            )}
        </header>
    )
}

export function CtaBand() {
    return (
        <section className="px-6 md:px-8 pb-20 lg:pb-28">
            <div className="max-w-[1160px] mx-auto rounded-[18px] bg-[var(--l-brand)] px-8 py-12 md:px-14 md:py-14 flex flex-col lg:flex-row lg:items-center justify-between gap-8">
                <div>
                    <h2 className="text-[28px] lg:text-[34px] leading-[1.15] font-light tracking-[-0.02em] text-white">
                        Essayez Tiqia 14 jours, <span className="font-semibold">gratuitement.</span>
                    </h2>
                    <p className="mt-3 text-[16px] text-white/80">Sur vos propres tickets, sans engagement.</p>
                </div>
                <a href={TRIAL_MAILTO} className={`${btnBase} shrink-0 self-start lg:self-auto h-12 px-7 text-[15px] bg-white text-[var(--l-brand)] hover:bg-[var(--l-tint)]`}>
                    Démarrer l&apos;essai gratuit
                </a>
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
                <nav className="flex flex-wrap items-center gap-x-5 gap-y-2">
                    {FOOTER_LINKS.map((l) => <Link key={l.href} href={l.href} className={navLink}>{l.label}</Link>)}
                </nav>
            </div>
        </footer>
    )
}
