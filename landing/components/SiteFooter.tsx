import Link from "next/link"
import { navLink } from "@/lib/landing-ui"

// Pied de page des pages éditoriales (faq, comparatif) : maillage interne vers les pages clés.
const LINKS = [
    { href: "/", label: "Accueil" },
    { href: "/tarifs", label: "Tarifs" },
    { href: "/faq", label: "FAQ" },
    { href: "/tiqia-vs-glpi-ai", label: "Tiqia vs GLPI AI" },
    { href: "/telecharger", label: "Télécharger" },
    { href: "/mentions-legales", label: "Mentions légales" },
    { href: "/politique-confidentialite", label: "Confidentialité" },
    { href: "/cgv", label: "CGV" },
]

export function SiteFooter() {
    return (
        <footer className="mt-auto border-t border-[var(--l-line)] px-6 md:px-8 py-8">
            <nav className="max-w-[1200px] mx-auto flex flex-wrap items-center gap-x-4 gap-y-2 text-[13px] text-[var(--l-ink-3)]">
                {LINKS.map((l) => (
                    <Link key={l.href} href={l.href} className={navLink}>{l.label}</Link>
                ))}
            </nav>
        </footer>
    )
}
