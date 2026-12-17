import Link from "next/link"
import { JsonLd } from "@/components/JsonLd"
import { SiteFooter } from "@/components/SiteFooter"
import { SiteHeader } from "@/components/SiteHeader"
import { SITE_URL } from "@/lib/brand"
import { btnPrimary, navLink } from "@/lib/landing-ui"
import { CONTACT_EMAIL } from "@/lib/offers"
import { pageMetadata } from "@/lib/seo"

// Page comparative factuelle. Sources GLPI AI : documentation publique de l'éditeur
// (help.glpi-project.org, plugins GLPI Network, consultée le 2026-12-17). Ne rien affirmer
// sur GLPI AI qui ne figure pas dans cette documentation, et revérifier à chaque mise à jour.
export const metadata = pageMetadata({
    title: "Tiqia ou GLPI AI, quelle solution pour votre GLPI ?",
    description:
        "Comparatif factuel entre GLPI AI et Tiqia pour GLPI. Abonnement requis, mise en place, fonctionnement dans le ticket, hébergement des données et prix.",
    path: "/tiqia-vs-glpi-ai",
})

const ROWS: { label: string; glpiAi: string; tiqia: string }[] = [
    {
        label: "Abonnement GLPI requis",
        glpiAi: "Abonnement GLPI Network (ou instance GLPI Network Cloud)",
        tiqia: "Aucun, fonctionne avec GLPI communautaire",
    },
    {
        label: "Mise en place",
        glpiAi: "Paramétrée par votre administrateur via un assistant (fournisseur, fonctionnalités, profils, indexation)",
        tiqia: "Livré installé et réglé sur votre documentation, avec vous",
    },
    {
        label: "Ce que fait le logiciel",
        glpiAi: "Boîte à outils large, dont chat assisté, résumé, traduction, aide à la rédaction, suggestion de catégorie",
        tiqia: "Une seule tâche, préparer la réponse aux demandes déjà documentées, en note privée dans chaque nouveau ticket",
    },
    {
        label: "Source des réponses",
        glpiAi: "Selon le paramétrage, dont indexation optionnelle des tickets et articles",
        tiqia: "Votre documentation, source citée dans chaque suggestion",
    },
    {
        label: "Quand la documentation ne couvre pas la demande",
        glpiAi: "Selon le paramétrage",
        tiqia: "Aucune suggestion déposée",
    },
    {
        label: "Validation humaine",
        glpiAi: "Selon la fonctionnalité utilisée",
        tiqia: "Systématique, le technicien relit et envoie",
    },
    {
        label: "Hébergement",
        glpiAi: "Auto-hébergé ou GLPI Network Cloud, fournisseur de modèle au choix",
        tiqia: "Sur votre serveur avec Mistral, ou Cloud hébergé en France",
    },
    {
        label: "Prix",
        glpiAi: "Inclus dans l'abonnement GLPI Network",
        tiqia: "5 900 € HT par an on-premise, 3 900 € HT par an Cloud, techniciens illimités",
    },
]

const articleJsonLd = {
    "@context": "https://schema.org",
    "@type": "Article",
    headline: "Tiqia ou GLPI AI, quelle solution pour votre GLPI ?",
    inLanguage: "fr-FR",
    url: `${SITE_URL}/tiqia-vs-glpi-ai`,
    dateModified: "2026-12-17",
    author: { "@id": `${SITE_URL}/#organization` },
    publisher: { "@id": `${SITE_URL}/#organization` },
}

const DEMO_MAILTO = `mailto:${CONTACT_EMAIL}?subject=${encodeURIComponent("Demande de démo")}`

export default function ComparatifPage() {
    return (
        <div className="landing force-light min-h-screen flex flex-col">
            <JsonLd data={articleJsonLd} />
            <SiteHeader showLocale={false} />

            <main className="flex-1 px-6 md:px-8 pt-16 pb-20 lg:pt-24 lg:pb-28">
                <article className="max-w-[56rem] mx-auto">
                    <p className="l-mono text-[12px] text-[var(--l-ink-3)]">Comparatif</p>
                    <h1 className="mt-3 text-[36px] leading-[1.1] lg:text-[44px] font-medium tracking-[-0.03em]">
                        Tiqia ou GLPI AI, quelle solution pour votre GLPI ?
                    </h1>
                    <p className="mt-5 text-[17px] leading-[27px] text-[var(--l-ink-2)]">
                        GLPI AI est le module de l&apos;éditeur de GLPI, réservé aux abonnés GLPI Network. C&apos;est une
                        boîte à outils complète que votre équipe paramètre elle-même. Tiqia fait une seule chose, préparer
                        dans chaque ticket la réponse aux demandes que votre documentation couvre déjà, et vous est livré
                        réglé, y compris sur GLPI communautaire.
                    </p>

                    <div className="mt-12 overflow-x-auto rounded-[16px] border border-[var(--l-line)] bg-[var(--l-card)]">
                        <table className="w-full min-w-[40rem] text-left text-[14px] leading-[22px]">
                            <caption className="sr-only">Comparatif entre GLPI AI et Tiqia pour GLPI</caption>
                            <thead>
                                <tr className="border-b border-[var(--l-line)]">
                                    <th scope="col" className="p-4 font-medium text-[var(--l-ink-3)]">Critère</th>
                                    <th scope="col" className="p-4 font-medium">GLPI AI</th>
                                    <th scope="col" className="p-4 font-medium">Tiqia pour GLPI</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-[var(--l-line)]">
                                {ROWS.map((r) => (
                                    <tr key={r.label} className="align-top">
                                        <th scope="row" className="p-4 font-medium text-[var(--l-ink-1)]">{r.label}</th>
                                        <td className="p-4 text-[var(--l-ink-2)]">{r.glpiAi}</td>
                                        <td className="p-4 text-[var(--l-ink-2)]">{r.tiqia}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>

                    <section className="mt-14 grid md:grid-cols-2 gap-10">
                        <div>
                            <h2 className="text-[20px] leading-[28px] font-medium">GLPI AI vous convient si</h2>
                            <p className="mt-3 text-[15px] leading-[25px] text-[var(--l-ink-2)]">
                                Vous êtes déjà abonné à GLPI Network et votre équipe a le temps de choisir un fournisseur,
                                de paramétrer les fonctionnalités et de les faire adopter par les techniciens.
                            </p>
                        </div>
                        <div>
                            <h2 className="text-[20px] leading-[28px] font-medium">Tiqia vous convient si</h2>
                            <p className="mt-3 text-[15px] leading-[25px] text-[var(--l-ink-2)]">
                                Vous êtes sur GLPI communautaire, ou vous voulez un résultat sans projet interne. Vos
                                techniciens trouvent la réponse prête dans le ticket, ils valident et envoient.
                            </p>
                        </div>
                    </section>

                    <p className="mt-12 text-[13px] leading-[20px] text-[var(--l-ink-3)]">
                        Informations sur GLPI AI tirées de la documentation publique de l&apos;éditeur, consultée en décembre 2026.
                        GLPI et GLPI Network sont des marques de leurs détenteurs respectifs.
                    </p>

                    <div className="mt-10 flex flex-col sm:flex-row sm:items-center gap-4">
                        <a href={DEMO_MAILTO} className={`${btnPrimary} h-12 px-5 text-[15px]`}>Voir Tiqia sur vos tickets</a>
                        <Link href="/faq" className={`${navLink} text-[15px] underline underline-offset-4`}>Lire la FAQ</Link>
                    </div>
                </article>
            </main>

            <SiteFooter />
        </div>
    )
}
