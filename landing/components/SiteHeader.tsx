"use client"

import Image from "next/image"
import Link from "next/link"
import { LanguageToggle } from "@/components/LanguageToggle"
import { BRAND_NAME } from "@/lib/brand"
import { focusRing } from "@/lib/landing-ui"

// En-tête simple des pages secondaires au style landing (tarifs, merci, faq).
// showLocale=false pour les pages rédigées en français seulement (faq, comparatif).
export function SiteHeader({ showLocale = true }: { showLocale?: boolean }) {
    return (
        <header className="border-b border-[var(--l-line)] bg-[var(--l-bg)] px-6 md:px-8">
            <div className="max-w-[1160px] mx-auto h-[var(--l-header-h)] flex items-center justify-between gap-6">
                <Link href="/" className={`inline-flex items-center min-h-11 rounded-[6px] ${focusRing}`}>
                    <Image src="/logo-Tiqia-noir.png" alt={BRAND_NAME} width={77} height={32} className="h-7 w-auto" priority />
                </Link>
                {showLocale && <LanguageToggle />}
            </div>
        </header>
    )
}
