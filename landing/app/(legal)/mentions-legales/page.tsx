import { pageMetadata } from "@/lib/seo"
import MentionsLegalesContent from "./MentionsLegalesContent"

export const metadata = pageMetadata({
    title: "Mentions légales",
    description:
        "Mentions légales du site tiqia.fr, éditeur du logiciel Tiqia pour GLPI.",
    path: "/mentions-legales",
})

export default function MentionsLegalesPage() {
    return <MentionsLegalesContent />
}
