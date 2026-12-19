import type { Metadata } from "next"
import IdentiteContent from "./IdentiteContent"

// Page de test de l'identité visuelle (étape « designer »). Non indexée, absente du sitemap.
export const metadata: Metadata = {
    title: "Identité visuelle, page de test",
    robots: { index: false, follow: false },
}

export default function IdentitePage() {
    return <IdentiteContent />
}
