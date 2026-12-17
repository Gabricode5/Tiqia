// Offre « Tiqia pour GLPI » : prix et liens de paiement Stripe (Payment Links).
//
// Renseignés dans les variables d'environnement du service Render de la landing, puis
// redéploiement (NEXT_PUBLIC_* est figée au BUILD) :
//   NEXT_PUBLIC_GLPI_PRICE_ONPREM   ex. "1 900 € HT"  (affiché suivi de « par an »)
//   NEXT_PUBLIC_GLPI_PRICE_HOSTED   ex. "2 900 € HT"
//   NEXT_PUBLIC_STRIPE_LINK_ONPREM  ex. https://buy.stripe.com/...
//   NEXT_PUBLIC_STRIPE_LINK_HOSTED
// Sans variable de prix : prix catalogue validés ci-dessous (les mêmes que lib/seo.ts et
// public/llms.txt, à garder alignés). Sans lien Stripe (ou lien non https) : le bouton ouvre un
// e-mail de commande à contact@tiqia.fr, la page reste donc publiable à tout moment.
//
// NB : process.env.NEXT_PUBLIC_X doit être écrit en toutes lettres pour être remplacé au build.
export const CONTACT_EMAIL = "contact@tiqia.fr"

export type PlanId = "on-premise" | "hebergee"

const httpsOnly = (url: string | undefined) => (url && url.startsWith("https://") ? url : null)

export const OFFERS: Record<PlanId, { price: string; paymentLink: string | null }> = {
    "on-premise": {
        price: process.env.NEXT_PUBLIC_GLPI_PRICE_ONPREM?.trim() || "5 900 € HT",
        paymentLink: httpsOnly(process.env.NEXT_PUBLIC_STRIPE_LINK_ONPREM?.trim()),
    },
    hebergee: {
        price: process.env.NEXT_PUBLIC_GLPI_PRICE_HOSTED?.trim() || "3 900 € HT",
        paymentLink: httpsOnly(process.env.NEXT_PUBLIC_STRIPE_LINK_HOSTED?.trim()),
    },
}

export function orderMailto(planName: string): string {
    const subject = `Commande Tiqia pour GLPI — ${planName}`
    return `mailto:${CONTACT_EMAIL}?subject=${encodeURIComponent(subject)}`
}
