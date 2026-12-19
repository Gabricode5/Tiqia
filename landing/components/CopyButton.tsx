"use client"

import { useEffect, useRef, useState } from "react"
import { Copy } from "lucide-react"
import { btnSecondary } from "@/lib/landing-ui"

// Coche tracée au trait (l-check dans globals.css), même graisse que les icônes Lucide à côté.
function DrawnCheck({ className }: { className?: string }) {
    return (
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.75} strokeLinecap="round" strokeLinejoin="round" aria-hidden className={`l-check ${className ?? ""}`}>
            <path d="M5 12.5l4.5 4.5L19 7.5" />
        </svg>
    )
}

// Bouton « copier » qui devient une coche (retour immédiat, < 0,4 s), avec impulsion de succès.
export function CopyButton({ text, label = "Copier", copiedLabel = "Copié", className = "", size = "md" }: {
    text: string; label?: string; copiedLabel?: string; className?: string; size?: "sm" | "md"
}) {
    const [copied, setCopied] = useState(false)
    const timer = useRef<ReturnType<typeof setTimeout> | null>(null)
    useEffect(() => () => { if (timer.current) clearTimeout(timer.current) }, [])

    const copy = async () => {
        try {
            await navigator.clipboard.writeText(text)
            setCopied(true)
            if (timer.current) clearTimeout(timer.current)
            timer.current = setTimeout(() => setCopied(false), 2000)
        } catch {
            // Presse-papiers refusé : le texte reste sélectionnable à la main.
        }
    }
    const dims = size === "sm" ? "h-8 gap-1.5 px-3 text-[12px]" : "h-11 gap-2 px-4 text-[14px]"
    const icon = size === "sm" ? "h-3.5 w-3.5" : "h-4 w-4"
    return (
        <button type="button" onClick={copy} className={`${btnSecondary} ${dims} ${copied ? "l-pulse" : ""} ${className}`}>
            {/* Les deux icônes sont superposées : fondu enchaîné avec flou, la coche se trace. */}
            <span className="l-swap" aria-hidden>
                <Copy data-on={!copied} className={icon} strokeWidth={1.5} />
                <span data-on={copied} className="inline-flex">
                    {copied && <DrawnCheck className={`${icon} text-[var(--l-brand)]`} />}
                </span>
            </span>
            <span aria-live="polite">{copied ? copiedLabel : label}</span>
        </button>
    )
}
