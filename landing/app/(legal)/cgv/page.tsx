import { pageMetadata } from "@/lib/seo"
import CgvContent from "./CgvContent"

export const metadata = pageMetadata({
    title: "Conditions générales de vente",
    description:
        "Conditions générales de vente du logiciel Tiqia pour GLPI.",
    path: "/cgv",
})

export default function CgvPage() {
    return <CgvContent />
}
