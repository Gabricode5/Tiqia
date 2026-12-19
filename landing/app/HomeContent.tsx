import Link from "next/link"
import { ArrowRight } from "lucide-react"
import { CtaBand, Label, MarketingFooter, MarketingHeader, Title } from "@/components/Marketing"
import { MailtoLink } from "@/components/MailtoLink"
import { ProductTabs } from "@/components/ProductTabs"
import { RevealBlock } from "@/components/Reveal"
import { btnPrimary, focusRing, navLink } from "@/lib/landing-ui"
import { TRIAL_MAILTO } from "@/lib/offers"

// Page d'accueil (refonte 2026-12-19), charte de la plaquette v11.
// Règles de contenu : aucun nom d'outil dans les accroches (les outils compatibles sont
// listés dans leur section), « logiciel » plutôt que « IA », aucun chiffre de gain non mesuré,
// pas de tiret long ni de deux-points dans le texte affiché.
// Disposition (passe premium) : hiérarchie par la typographie et l'espace, pas par des boîtes.
// Pas de grille de cartes : les arguments sont des rangées éditoriales (titre à gauche,
// liste à droite), un seul bouton principal par écran.

const BENEFITS = [
    { title: "Moins de temps sur le répétitif", desc: "Les réponses aux demandes courantes arrivent préparées. Vos techniciens gardent leur énergie pour les vrais incidents." },
    { title: "La même qualité pour tous", desc: "Chaque réponse s'appuie sur la même documentation, quel que soit le technicien, débutant ou expérimenté." },
    { title: "Opérationnel sans projet", desc: "Nous installons et réglons Tiqia sur votre documentation. Aucune équipe dédiée à mobiliser chez vous." },
]

const STEPS = [
    { title: "Lecture du ticket", desc: "Tiqia lit les nouveaux tickets dès leur arrivée." },
    { title: "Suggestion en note interne", desc: "Une réponse rédigée à partir de vos procédures, source citée, invisible du demandeur." },
    { title: "Validation", desc: "Le technicien relit, ajuste et envoie. Ou l'ignore." },
]

const TRUST = [
    { title: "L'humain décide", desc: "Chaque suggestion est marquée à valider. Rien ne part sans le technicien." },
    { title: "Pas de réponse inventée", desc: "Si la documentation ne couvre pas le sujet, Tiqia ne propose rien." },
    { title: "Données souveraines", desc: "Installé sur votre serveur, traitement par Mistral, fournisseur européen. Vos tickets restent chez vous." },
]


const PLANS = [
    { name: "Tiqia sur votre serveur", price: "5 900 €", monthly: "soit 492 € par mois", desc: "Vos tickets et votre base restent chez vous. Techniciens illimités.", recommended: true },
    { name: "Tiqia Cloud", price: "3 900 €", monthly: "soit 325 € par mois", desc: "Hébergé en France. Techniciens illimités.", recommended: false },
]

const CONTAINER = "max-w-[1160px] mx-auto"
const linkArrow = `group inline-flex items-center gap-2 min-h-11 rounded-full text-[16px] font-medium text-[var(--l-ink-1)] ${focusRing}`

// Rangée éditoriale : titre de section à gauche, points à droite séparés par un simple filet.
function EditorialRows({ label, title, items, intro, proof }: {
    label: string
    title: { light: string; strong: string }
    items: readonly { title: string; desc: string }[]
    intro?: React.ReactNode
    proof?: React.ReactNode
}) {
    return (
        <div className={`${CONTAINER} grid lg:grid-cols-12 gap-x-12 gap-y-14`}>
            <div className="lg:col-span-5">
                <Label>{label}</Label>
                <Title light={title.light} strong={title.strong} className="mt-6" />
                {intro && <div className="l-body mt-8">{intro}</div>}
                {proof && <p className="l-small mt-8 max-w-[44ch]"><span className="text-[var(--l-brand)] font-medium">Preuve.</span> {proof}</p>}
            </div>
            <ul className="lg:col-span-6 lg:col-start-7 lg:pt-12 space-y-14">
                {items.map((b, i) => (
                    <li key={b.title}>
                        <RevealBlock delay={i * 0.08}>
                            <h3 className="l-h3">{b.title}</h3>
                            <p className="l-body mt-3">{b.desc}</p>
                        </RevealBlock>
                    </li>
                ))}
            </ul>
        </div>
    )
}

export default function HomeContent() {
    return (
        <div className="landing min-h-dvh flex flex-col">

            <MarketingHeader />

            <main id="contenu" tabIndex={-1} className="outline-none flex-1">

                {/* Hero : aligné à gauche sur la même ligne que le logo, titre très grand. */}
                <section className="px-6 md:px-8 pt-20 pb-24 md:pt-28 lg:pt-40 lg:pb-40">
                    <div className={CONTAINER}>
                        <Label className="l-rise">Logiciel pour le support informatique</Label>
                        <Title
                            as="h1"
                            size="hero"
                            light="Vos techniciens ont mieux à faire que de"
                            strong="répondre deux fois à la même question."
                            accent
                            className="l-rise [--i:1] mt-8 max-w-[15ch]"
                        />
                        <p className="l-lead l-rise [--i:2] mt-10">
                            Le ticket arrive, la réponse est déjà prête dans votre outil de support, tirée de votre documentation.{" "}
                            <span className="text-[var(--l-ink-1)]">Le technicien relit, valide, envoie.</span>
                        </p>
                        {/* Un seul bouton dans le hero. La démonstration est proposée dans l'appel final. */}
                        <div className="l-rise [--i:3] mt-12">
                            <MailtoLink href={TRIAL_MAILTO} ripple={{ color: "oklch(1 0 0)" }} className={`${btnPrimary} h-13 px-8 text-[16px]`}>Essai gratuit de 14 jours sur vos tickets</MailtoLink>
                        </div>
                        <p className="l-small l-rise [--i:3] mt-6">Sans engagement. Installé et réglé avec vous.</p>

                        <div className="mt-20 lg:mt-28">
                            <ProductTabs parallax />
                        </div>
                    </div>
                </section>

                {/* Pourquoi Tiqia */}
                <section className="l-section px-6 md:px-8">
                    <EditorialRows
                        label="Pourquoi Tiqia"
                        title={{ light: "Vos procédures existent déjà.", strong: "Tiqia les met dans le ticket." }}
                        intro={<>
                            Mots de passe, accès, messagerie, VPN. Ces demandes reviennent sans cesse et mobilisent vos techniciens sur des réponses déjà écrites quelque part.{" "}
                            <span className="text-[var(--l-ink-1)]">Tiqia prépare la réponse quand votre documentation couvre la demande.</span>
                        </>}
                        items={BENEFITS}
                        proof="La capture en haut de page est un vrai ticket, avec la réponse préparée par Tiqia en note privée."
                    />
                </section>

                {/* Comment ça marche : étapes puis la vraie capture, dans GLPI ou Jira (onglets). */}
                <section id="fonctionnement" className="l-section px-6 md:px-8 bg-[var(--l-tint)]">
                    <div className={CONTAINER}>
                        <Label>Comment ça fonctionne</Label>
                        <Title light="Une note interne en plus." strong="Rien à changer dans vos habitudes." className="mt-6 max-w-[20ch]" />
                        <ol className="mt-20 grid md:grid-cols-3 gap-x-12 gap-y-12">
                            {STEPS.map((st, i) => (
                                <li key={st.title}>
                                    <RevealBlock delay={i * 0.1}>
                                    <span className="l-num block text-[44px] leading-none tracking-[-0.03em] text-[var(--l-brand)]">{String(i + 1).padStart(2, "0")}</span>
                                    <h3 className="l-h3 mt-6">{st.title}</h3>
                                    <p className="l-body mt-3">{st.desc}</p>
                                    </RevealBlock>
                                </li>
                            ))}
                        </ol>
                    </div>
                </section>

                {/* Confiance */}
                <section id="confiance" className="l-section px-6 md:px-8">
                    <EditorialRows
                        label="Un risque maîtrisé"
                        title={{ light: "Le logiciel prépare.", strong: "Votre technicien décide." }}
                        items={TRUST}
                        proof="La suggestion porte la mention à valider et reste en note privée. Le demandeur ne la voit jamais."
                    />
                </section>

                {/* Tarifs : une offre mise en avant, l'autre en retrait. Un seul bouton principal. */}
                <section className="px-6 md:px-8 pb-28 lg:pb-52">
                    <div className={CONTAINER}>
                        <Label>Tarifs</Label>
                        <Title light="Un prix fixe." strong="Techniciens illimités." className="mt-6" />
                        <div className="mt-16 grid md:grid-cols-2 gap-6 lg:gap-10 items-stretch">
                            {PLANS.map((p) => (
                                <div
                                    key={p.name}
                                    className={`flex flex-col rounded-[28px] p-8 lg:p-12 ${p.recommended ? "bg-[var(--l-tint)]" : "shadow-[inset_0_0_0_1px_var(--l-line)]"}`}
                                >
                                    <div className="flex items-center justify-between gap-4">
                                        <p className="l-label text-[var(--l-ink-1)]">{p.name}</p>
                                        {p.recommended && <p className="l-label text-[var(--l-brand)]">Recommandé</p>}
                                    </div>
                                    <p className="mt-10 flex items-baseline gap-3">
                                        <span className="l-num text-[64px] leading-none tracking-[-0.035em] text-[var(--l-ink-1)]">{p.price}</span>
                                        <span className="l-small">HT par an</span>
                                    </p>
                                    <p className="l-small mt-3">{p.monthly}</p>
                                    <p className="l-body mt-8">{p.desc}</p>
                                    <div className="mt-auto pt-10">
                                        {p.recommended ? (
                                            <MailtoLink href={TRIAL_MAILTO} ripple={{ color: "oklch(1 0 0)" }} className={`${btnPrimary} w-full h-13 text-[16px]`}>Démarrer l&apos;essai gratuit</MailtoLink>
                                        ) : (
                                            <MailtoLink href={TRIAL_MAILTO} className={linkArrow}>
                                                Démarrer l&apos;essai en Cloud
                                                <ArrowRight className="h-4 w-4 transition-transform duration-200 group-hover:translate-x-0.5" strokeWidth={1.75} />
                                            </MailtoLink>
                                        )}
                                    </div>
                                </div>
                            ))}
                        </div>
                        <p className="l-small mt-10 max-w-[70ch]">
                            Prix hors taxes. Maintenance et mises à jour incluses dans l&apos;abonnement, communes à tous les clients. Les développements spécifiques sont facturés à part.{" "}
                            <Link href="/tarifs" className={`${navLink} underline underline-offset-4`}>Détail des offres et prérequis</Link>
                        </p>
                        <p className="l-small mt-4">Compatible avec GLPI (y compris la version communautaire, sans abonnement GLPI Network) et Jira Service Management Cloud. Autres outils sur demande.</p>
                    </div>
                </section>

                <CtaBand />
            </main>

            <MarketingFooter />
        </div>
    )
}
