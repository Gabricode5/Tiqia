import { pageMetadata } from "@/lib/seo"
import TarifsContent from "./TarifsContent"

export const metadata = pageMetadata({
    title: "Tarifs, sur votre serveur ou en Cloud",
    description:
        "Tiqia sur votre serveur à 5 900 € HT par an, ou Cloud hébergé en France à 3 900 € HT par an. Techniciens illimités, maintenance incluse, essai gratuit 14 jours.",
    path: "/tarifs",
})

export default function TarifsPage() {
    return <TarifsContent />
}
