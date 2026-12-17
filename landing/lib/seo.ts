import { BRAND_NAME, SITE_URL } from "@/lib/brand"
import { CONTACT_EMAIL } from "@/lib/offers"

// Référencement (SEO) et lisibilité par les assistants de recherche (GEO).
// Source unique des textes de métadonnées et des données structurées schema.org.
// Règles de contenu : on parle de logiciel et de résultat, aucun chiffre de gain non mesuré,
// prix conformes à l'offre validée (HT, par an).

export const SITE_TITLE = `${BRAND_NAME} | Suggestions de réponse dans vos tickets GLPI`
export const SITE_DESCRIPTION =
    "Logiciel pour GLPI qui dépose dans chaque ticket une suggestion de réponse fondée sur votre documentation. Le technicien valide. Installé chez vous, essai 14 jours."

export const OG_IMAGE = "/tiqia-vsl-poster.jpg"

export const PRICES = {
    onPremise: { amount: "5900", label: "5 900 € HT par an" },
    cloud: { amount: "3900", label: "3 900 € HT par an" },
} as const

const ORG_ID = `${SITE_URL}/#organization`

export const organizationJsonLd = {
    "@context": "https://schema.org",
    "@type": "Organization",
    "@id": ORG_ID,
    name: BRAND_NAME,
    url: SITE_URL,
    logo: `${SITE_URL}/logo-Tiqia-noir.png`,
    email: CONTACT_EMAIL,
    areaServed: "FR",
    contactPoint: {
        "@type": "ContactPoint",
        contactType: "sales",
        email: CONTACT_EMAIL,
        availableLanguage: ["French"],
    },
}

export const websiteJsonLd = {
    "@context": "https://schema.org",
    "@type": "WebSite",
    "@id": `${SITE_URL}/#website`,
    name: BRAND_NAME,
    url: SITE_URL,
    inLanguage: "fr-FR",
    publisher: { "@id": ORG_ID },
}

export const softwareJsonLd = {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    "@id": `${SITE_URL}/#software`,
    name: `${BRAND_NAME} pour GLPI`,
    applicationCategory: "BusinessApplication",
    applicationSubCategory: "Support informatique, helpdesk GLPI",
    operatingSystem: "Linux (Docker)",
    url: SITE_URL,
    inLanguage: "fr-FR",
    description:
        "Passerelle pour GLPI. Le logiciel lit les nouveaux tickets et dépose une suggestion de réponse en note privée, fondée sur la documentation du service informatique avec la source citée. Le technicien valide avant envoi. Si la documentation ne couvre pas la demande, aucune suggestion n'est déposée. Fonctionne avec GLPI communautaire, modèle Mistral, données conservées chez le client.",
    featureList: [
        "Suggestion de réponse en note privée dans GLPI, à valider par le technicien",
        "Réponses fondées sur votre documentation, source citée",
        "Aucune suggestion si la documentation ne couvre pas la demande",
        "Installation sur votre serveur, vos tickets restent chez vous",
        "Compatible GLPI communautaire, sans abonnement GLPI Network",
        "Modèle de langage Mistral, fournisseur européen",
        "Techniciens illimités, maintenance et mises à jour incluses",
    ],
    publisher: { "@id": ORG_ID },
    offers: [
        {
            "@type": "Offer",
            name: "Hébergé chez vous (on-premise)",
            price: PRICES.onPremise.amount,
            priceCurrency: "EUR",
            url: `${SITE_URL}/tarifs`,
            priceSpecification: {
                "@type": "UnitPriceSpecification",
                price: PRICES.onPremise.amount,
                priceCurrency: "EUR",
                valueAddedTaxIncluded: false,
                unitText: "an",
            },
        },
        {
            "@type": "Offer",
            name: "Cloud hébergé en France",
            price: PRICES.cloud.amount,
            priceCurrency: "EUR",
            url: `${SITE_URL}/tarifs`,
            priceSpecification: {
                "@type": "UnitPriceSpecification",
                price: PRICES.cloud.amount,
                priceCurrency: "EUR",
                valueAddedTaxIncluded: false,
                unitText: "an",
            },
        },
    ],
}

// Questions de responsables support et de DSI. Réponses en texte brut : elles alimentent
// à la fois la page /faq et le JSON-LD FAQPage, qui doivent rester strictement identiques.
export const FAQ: { q: string; a: string }[] = [
    {
        q: "Qu'est-ce que Tiqia pour GLPI ?",
        a: "Un logiciel qui se branche sur votre GLPI. À chaque nouveau ticket, il dépose une suggestion de réponse en note privée, préfixée « [Suggestion IA - à valider] », rédigée à partir de votre documentation interne avec la source citée. Vos techniciens relisent, corrigent si besoin et envoient.",
    },
    {
        q: "Le logiciel répond-il seul aux utilisateurs ?",
        a: "Non. La suggestion reste en note privée, invisible du demandeur. Seul le technicien décide de l'envoyer. L'humain garde la main sur chaque réponse.",
    },
    {
        q: "Que se passe-t-il si notre documentation ne couvre pas la demande ?",
        a: "Le logiciel ne dépose rien. Il préfère se taire plutôt que proposer une réponse qui ne s'appuie pas sur vos procédures.",
    },
    {
        q: "Faut-il un abonnement GLPI Network ?",
        a: "Non. Tiqia fonctionne avec GLPI communautaire, la version gratuite. Il utilise l'API REST de GLPI avec un compte dédié.",
    },
    {
        q: "Quelle différence avec GLPI AI ?",
        a: "GLPI AI est le module de l'éditeur de GLPI, inclus dans les abonnements GLPI Network, que vous paramétrez vous-même. Tiqia fonctionne sans abonnement GLPI Network et vous est livré clé en main, installé et réglé sur votre propre documentation, sans projet interne à mener.",
    },
    {
        q: "Où sont stockés nos tickets et notre documentation ?",
        a: "Avec l'offre on-premise, le logiciel est installé sur votre serveur. Vos tickets et votre documentation restent dans votre réseau et vous utilisez votre propre clé Mistral. L'offre Cloud est hébergée en France.",
    },
    {
        q: "Quel modèle de langage utilise Tiqia ?",
        a: "Mistral, un fournisseur européen.",
    },
    {
        q: "De quoi avons-nous besoin pour l'installer ?",
        a: "GLPI 10 avec l'API REST activée, et pour l'offre on-premise un serveur Linux avec Docker, 2 Go de RAM et 5 Go de disque libres. Vos procédures en .txt, .pdf ou .docx. L'installation se fait en une commande, puis se poursuit guidée dans le navigateur.",
    },
    {
        q: "Combien coûte Tiqia ?",
        a: "On-premise, 5 900 € HT par an, techniciens illimités. Cloud hébergé en France, 3 900 € HT par an. Pas de facturation au volume de tickets. Maintenance et mises à jour incluses, dont la compatibilité avec les nouvelles versions de GLPI et les correctifs de sécurité.",
    },
    {
        q: "Peut-on l'essayer avant de s'engager ?",
        a: "Oui. Essai gratuit de 14 jours, sans engagement. Le logiciel démarre en mode à blanc, rien n'est écrit dans GLPI tant que vous ne l'avez pas décidé.",
    },
    {
        q: "Pour quels services informatiques Tiqia est-il fait ?",
        a: "Pour les services informatiques internes sous GLPI qui reçoivent beaucoup de demandes de niveau 1 répétitives et déjà documentées, et qui n'ont pas d'équipe dédiée pour paramétrer eux-mêmes un outil de ce type. Collectivités, établissements de santé, universités, ETI et ESN.",
    },
]

export const faqJsonLd = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    "@id": `${SITE_URL}/faq#faq`,
    inLanguage: "fr-FR",
    mainEntity: FAQ.map(({ q, a }) => ({
        "@type": "Question",
        name: q,
        acceptedAnswer: { "@type": "Answer", text: a },
    })),
}

// Métadonnées d'une page publique : titre, description, URL canonique et Open Graph cohérents.
// Next fusionne openGraph de façon superficielle : on le redéfinit donc en entier ici.
export function pageMetadata({ title, description, path }: { title: string; description: string; path: string }) {
    const url = path === "/" ? SITE_URL : `${SITE_URL}${path}`
    return {
        title,
        description,
        alternates: { canonical: path },
        openGraph: {
            type: "website" as const,
            locale: "fr_FR",
            url,
            siteName: BRAND_NAME,
            title: `${title} | ${BRAND_NAME}`,
            description,
            images: [{ url: OG_IMAGE, alt: `${BRAND_NAME} pour GLPI` }],
        },
    }
}
