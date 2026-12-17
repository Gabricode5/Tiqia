import { pageMetadata } from "@/lib/seo"
import TarifsContent from "./TarifsContent"

export const metadata = pageMetadata({
    title: "Tarifs pour GLPI, on-premise et Cloud",
    description:
        "Tiqia pour GLPI on-premise à 5 900 € HT par an, techniciens illimités, ou Cloud hébergé en France à 3 900 € HT par an. Maintenance incluse, essai gratuit 14 jours.",
    path: "/tarifs",
})

export default function TarifsPage() {
    return <TarifsContent />
}
