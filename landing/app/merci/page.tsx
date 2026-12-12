import MerciContent from "./MerciContent"

// Page de retour après un paiement Stripe (URL de confirmation du Payment Link).
export const metadata = {
    title: "Merci pour votre commande — Tiqia",
    robots: { index: false, follow: false },
}

export default function MerciPage() {
    return <MerciContent />
}
