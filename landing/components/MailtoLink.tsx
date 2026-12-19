"use client"

import { useEffect, useRef, useState } from "react"
import { createPortal } from "react-dom"
import { X } from "lucide-react"
import { CONTACT_EMAIL } from "@/lib/offers"
import { CopyButton } from "@/components/CopyButton"
import { RippleButton } from "@/components/magicui/ripple-button"

// Lien mailto avec retour immédiat (loi de Doherty) : beaucoup de postes professionnels n'ont
// pas de client de messagerie par défaut, le clic semble alors ne rien faire. On laisse le
// mailto s'ouvrir normalement et on affiche en plus un toast avec l'adresse à copier.
// ripple : bouton principal Magic UI « Ripple Button » (onde au point de clic, retour < 100 ms).
// C'est un <button> : il ouvre la messagerie lui-même, le toast reste identique.
export function MailtoLink({ href, className, children, ripple }: {
    href: string
    className?: string
    children: React.ReactNode
    ripple?: { color: string }
}) {
    const [open, setOpen] = useState(false)
    // Le toast est rendu à la racine .landing : un parent animé (transform) ou flouté (backdrop-filter,
    // comme l'en-tête) deviendrait sinon le repère du position: fixed et le toast sortirait du coin d'écran.
    const [host, setHost] = useState<Element | null>(null)
    const anchor = useRef<HTMLElement>(null)
    const timer = useRef<ReturnType<typeof setTimeout> | null>(null)

    const close = () => {
        if (timer.current) clearTimeout(timer.current)
        setOpen(false)
    }

    useEffect(() => {
        if (!open) return
        const onKey = (e: KeyboardEvent) => e.key === "Escape" && close()
        window.addEventListener("keydown", onKey)
        return () => window.removeEventListener("keydown", onKey)
    }, [open])

    useEffect(() => () => { if (timer.current) clearTimeout(timer.current) }, [])

    const onClick = () => {
        setHost(anchor.current?.closest(".landing") ?? document.body)
        if (timer.current) clearTimeout(timer.current)
        setOpen(true)
        timer.current = setTimeout(() => setOpen(false), 10000)
    }

    return (
        <>
            {ripple ? (
                <RippleButton
                    ref={anchor as React.RefObject<HTMLButtonElement>}
                    type="button"
                    rippleColor={ripple.color}
                    duration="500ms"
                    onClick={() => { onClick(); window.location.href = href }}
                    className={`border-0 px-0 py-0 ${className ?? ""}`}
                >
                    {children}
                </RippleButton>
            ) : (
                <a ref={anchor as React.RefObject<HTMLAnchorElement>} href={href} onClick={onClick} className={className}>{children}</a>
            )}
            {host && createPortal(<div aria-live="polite" className="fixed inset-x-4 bottom-4 z-[60] flex justify-center pointer-events-none sm:inset-x-auto sm:right-6 sm:bottom-6">
                {open && (
                    <div role="status" className="l-toast pointer-events-auto w-full max-w-[24rem] rounded-[14px] border border-[var(--l-line)] bg-white p-4 shadow-[0_12px_32px_oklch(0.19_0.009_255.6/0.14)]">
                        <div className="flex items-start gap-3">
                            <div className="flex-1 text-left">
                                <p className="text-[14px] font-medium leading-[20px] text-[var(--l-ink-1)]">Votre messagerie s&apos;ouvre.</p>
                                <p className="mt-1 text-[13px] leading-[19px] text-[var(--l-ink-2)]">Rien ne s&apos;est ouvert ? Écrivez-nous à {CONTACT_EMAIL}</p>
                            </div>
                            <button
                                type="button"
                                onClick={close}
                                aria-label="Fermer"
                                className="-m-2 inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-[10px] text-[var(--l-ink-2)] hover:bg-[var(--l-tint)] hover:text-[var(--l-ink-1)] outline-none focus-visible:ring-2 focus-visible:ring-brand"
                            >
                                <X className="h-4 w-4" strokeWidth={1.5} />
                            </button>
                        </div>
                        <CopyButton text={CONTACT_EMAIL} label="Copier l'adresse" className="mt-3" />
                    </div>
                )}
            </div>, host)}
        </>
    )
}
