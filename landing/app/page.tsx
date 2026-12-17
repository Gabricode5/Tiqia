import type { Metadata } from "next"
import HomeContent from "./HomeContent"
import { SITE_URL } from "@/lib/brand"
import { OG_IMAGE, SITE_DESCRIPTION, SITE_TITLE } from "@/lib/seo"

// Titre absolu (sans le gabarit "%s | Tiqia") : l'accueil porte déjà la marque en tête.
export const metadata: Metadata = {
    title: { absolute: SITE_TITLE },
    description: SITE_DESCRIPTION,
    alternates: { canonical: "/" },
    openGraph: {
        type: "website",
        locale: "fr_FR",
        url: SITE_URL,
        siteName: "Tiqia",
        title: SITE_TITLE,
        description: SITE_DESCRIPTION,
        images: [{ url: OG_IMAGE, alt: "Tiqia pour GLPI" }],
    },
}

export default function HomePage() {
    return <HomeContent />
}
