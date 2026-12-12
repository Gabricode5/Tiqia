// Classes partagées par les pages publiques au style « landing » (accueil, tarifs, merci).
export const focusRing = "outline-none focus-visible:ring-2 focus-visible:ring-brand focus-visible:ring-offset-2 focus-visible:ring-offset-[var(--l-bg)]"
export const btnBase = `inline-flex items-center justify-center whitespace-nowrap rounded-[8px] font-medium transition-[background-color,border-color,color,transform] duration-150 ease-[var(--l-ease)] active:scale-[0.98] ${focusRing}`
export const btnPrimary = `${btnBase} bg-brand text-white hover:bg-[var(--l-brand-hover)]`
export const btnSecondary = `${btnBase} bg-[var(--l-card)] text-[var(--l-ink-1)] border border-[var(--l-line)] hover:bg-[var(--l-raised)]`
export const navLink = "text-[var(--l-ink-2)] hover:text-[var(--l-ink-1)] transition-colors duration-150"
