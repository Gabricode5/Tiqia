import { pageMetadata } from "@/lib/seo"
import TelechargerContent from "./TelechargerContent"

export const metadata = pageMetadata({
    title: "Télécharger le logiciel pour GLPI",
    description:
        "Téléchargez Tiqia pour GLPI et installez-le sur votre serveur Linux en une commande. Fichier hébergé en France.",
    path: "/telecharger",
})

export default function TelechargerPage() {
    return <TelechargerContent />
}
