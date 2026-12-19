import Link from "next/link"
import { JsonLd } from "@/components/JsonLd"
import { CtaBand, Label, MarketingFooter, MarketingHeader, Title } from "@/components/Marketing"
import { SITE_URL } from "@/lib/brand"
import { navLink } from "@/lib/landing-ui"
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
        tiqia: "Votre documentation interne, source citée dans chaque suggestion",
    },
    {
        label: "Quand la documentation ne couvre pas la demande",
        glpiAi: "Selon le paramétrage",
        tiqia: "Rien n'est proposé",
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
        tiqia: "5 900 € HT par an sur votre serveur, 3 900 € HT par an en Cloud, techniciens illimités",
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


export default function ComparatifPage() {
    return (
        <div className="landing force-light min-h-dvh flex flex-col">
            <JsonLd data={articleJsonLd} />
            <MarketingHeader />

            <main id="contenu" tabIndex={-1} className="outline-none flex-1 px-6 md:px-8 pt-20 pb-28 md:pt-28 lg:pt-40 lg:pb-48">
                <article className="max-w-[1160px] mx-auto [&>*]:max-w-[60rem]">
                    <Label>Comparatif</Label>
                    <Title as="h1" light="Tiqia ou GLPI AI," strong="quelle solution pour votre GLPI ?" size="page" className="mt-6 " />
                    <p className="l-small mt-4">Mis à jour le <time dateTime={articleJsonLd.dateModified}>17 décembre 2026</time></p>
                    <p className="l-lead mt-8">
                        GLPI AI est le module de l&apos;éditeur de GLPI, réservé aux abonnés GLPI Network. C&apos;est une
                        boîte à outils complète que votre équipe paramètre elle-même. Tiqia fait une seule chose, préparer
                        dans chaque ticket la réponse aux demandes que votre documentation couvre déjà, et vous est livré
                        réglé, y compris sur GLPI communautaire.
                    </p>

                    {/* Sur mobile le tableau défile : bord droit masqué en fondu pour signaler la suite. */}
                    <div className="mt-20 -mx-6 px-6 md:mx-0 md:px-0 overflow-x-auto [mask-image:linear-gradient(to_right,black_80%,transparent)] md:[mask-image:none]">
                        <table className="w-full min-w-[40rem] text-left text-[16px] leading-[1.55]">
                            <caption className="sr-only">Comparatif entre GLPI AI et Tiqia pour GLPI</caption>
                            <thead>
                                <tr className="border-b border-[var(--l-line)]">
                                    <th scope="col" className="py-4 pr-6 l-label text-[var(--l-ink-3)]">Critère</th>
                                    <th scope="col" className="py-4 pr-6 l-label text-[var(--l-ink-1)]">GLPI AI</th>
                                    <th scope="col" className="py-4 px-6 l-label text-[var(--l-brand)] bg-[var(--l-tint)] rounded-t-[16px]">Tiqia</th>
                                </tr>
                            </thead>
                            <tbody className="divide-y divide-[var(--l-line)]">
                                {ROWS.map((r) => (
                                    <tr key={r.label} className="align-top">
                                        <th scope="row" className="py-6 pr-6 font-semibold text-[var(--l-ink-1)]">{r.label}</th>
                                        <td className="py-6 pr-6 text-[var(--l-ink-2)]">{r.glpiAi}</td>
                                        <td className="py-6 px-6 text-[var(--l-ink-1)] bg-[var(--l-tint)]">{r.tiqia}</td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>

                    <section className="mt-32 grid md:grid-cols-2 gap-16">
                        <div>
                            <h2 className="l-display text-[30px] leading-[1.15] tracking-[-0.02em]">GLPI AI vous convient si</h2>
                            <p className="mt-3 l-body">
                                Vous êtes déjà abonné à GLPI Network et votre équipe a le temps de choisir un fournisseur,
                                de paramétrer les fonctionnalités et de les faire adopter par les techniciens.
                            </p>
                        </div>
                        <div>
                            <h2 className="l-display text-[30px] leading-[1.15] tracking-[-0.02em]">Tiqia vous convient si</h2>
                            <p className="mt-3 l-body">
                                Vous êtes sur GLPI communautaire, ou vous voulez un résultat sans projet interne. Vos
                                techniciens trouvent la réponse prête dans le ticket, ils valident et envoient.
                            </p>
                        </div>
                    </section>

                    <p className="l-small mt-16">
                        Informations sur GLPI AI tirées de la documentation publique de l&apos;éditeur, consultée en décembre 2026.
                        GLPI et GLPI Network sont des marques de leurs détenteurs respectifs.
                    </p>

                    <p className="mt-12 text-[17px] text-[var(--l-ink-2)]">
                        D&apos;autres questions avant d&apos;essayer ?{" "}
                        <Link href="/faq" className={`${navLink} underline underline-offset-4`}>Lire la FAQ</Link>
                    </p>
                </article>
            </main>

            <CtaBand />
            <MarketingFooter />
        </div>
    )
}
