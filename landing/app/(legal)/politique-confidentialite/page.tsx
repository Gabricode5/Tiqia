import { pageMetadata } from "@/lib/seo"
import PolitiqueConfidentialiteContent from "./PolitiqueConfidentialiteContent"

export const metadata = pageMetadata({
    title: "Politique de confidentialité",
    description:
        "Politique de confidentialité de Tiqia : données traitées, finalités, sous-traitants et droits.",
    path: "/politique-confidentialite",
})

export default function PolitiqueConfidentialitePage() {
    return <PolitiqueConfidentialiteContent />
}
