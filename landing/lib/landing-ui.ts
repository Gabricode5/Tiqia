// Classes partagées par les pages publiques au style « landing » (accueil, tarifs, merci).
// Un seul anneau de focus pour tout le site (skill design, lot 1), visible au clavier seulement.
export const focusRing = "outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--l-bg)]"
export const btnBase = `inline-flex items-center justify-center whitespace-nowrap rounded-full font-medium transition-[background-color,border-color,color,transform] duration-150 ease-[var(--l-ease)] active:scale-[0.98] ${focusRing}`
export const btnPrimary = `${btnBase} bg-[var(--l-brand)] text-white hover:bg-[var(--l-brand-hover)]`
export const btnSecondary = `${btnBase} bg-white text-[var(--l-ink-1)] border border-[var(--l-line)] hover:bg-[var(--l-tint)]`
export const navLink = `rounded-[4px] text-[var(--l-ink-2)] hover:text-[var(--l-ink-1)] transition-colors duration-150 ${focusRing}`
