import Image from "next/image"
import Link from "next/link"
import { CtaBand, Label, MarketingFooter, MarketingHeader, Title } from "@/components/Marketing"
import { MailtoLink } from "@/components/MailtoLink"
import { btnBase, btnPrimary, navLink } from "@/lib/landing-ui"
import { DEMO_MAILTO, TRIAL_MAILTO } from "@/lib/offers"

// Page d'accueil (refonte 2026-12-19), charte de la plaquette v11.
// Règles de contenu : aucun nom d'outil dans les accroches (les outils compatibles sont
// listés dans leur section), « logiciel » plutôt que « IA », aucun chiffre de gain non mesuré,
// pas de tiret long ni de deux-points dans le texte affiché.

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

const TOOLS = [
    { title: "GLPI", desc: "Y compris la version communautaire gratuite, sans abonnement GLPI Network." },
    { title: "Jira Service Management", desc: "Version Cloud." },
    { title: "Autres outils de support", desc: "Sur demande." },
]

const PLANS = [
    { name: "Tiqia sur votre serveur", price: "5 900 €", monthly: "soit 492 € par mois", desc: "Vos tickets et votre base restent chez vous. Techniciens illimités.", recommended: true },
    { name: "Tiqia Cloud", price: "3 900 €", monthly: "soit 325 € par mois", desc: "Hébergé en France. Techniciens illimités.", recommended: false },
]

const btnGhost = `${btnBase} border border-[var(--l-line)] text-[var(--l-ink-1)] hover:bg-[var(--l-tint)]`

function Pill({ children, className }: { children: React.ReactNode; className: string }) {
    return (
        <span className={`absolute hidden sm:inline-flex items-center rounded-full bg-[var(--l-brand)] px-3.5 py-1.5 text-[12px] font-medium text-white shadow-[0_6px_16px_oklch(0.5_0.235_265/0.28)] ${className}`}>
            {children}
        </span>
    )
}

export default function HomeContent() {
    return (
        <div className="landing min-h-dvh flex flex-col">

            <MarketingHeader />

            <main id="contenu" tabIndex={-1} className="outline-none flex-1">

                {/* Hero */}
                <section className="px-6 md:px-8 pt-20 pb-20 lg:pt-28 lg:pb-28">
                    <div className="max-w-[1160px] mx-auto text-center">
                        <Label className="l-rise">Logiciel pour le support informatique</Label>
                        <Title
                            as="h1"
                            light="Vos techniciens ont mieux à faire que de"
                            strong="répondre deux fois à la même question."
                            accent
                            className="l-rise [--i:1] mt-6 mx-auto max-w-[52rem] text-[38px] leading-[1.12] sm:text-[48px] lg:text-[60px] lg:leading-[1.06]"
                        />
                        <p className="l-rise [--i:2] mt-7 mx-auto max-w-[40rem] text-[18px] leading-[30px] text-[var(--l-ink-3)]">
                            Le ticket arrive, la réponse est déjà prête dans votre outil de support, tirée de votre documentation.{" "}
                            <span className="font-medium text-[var(--l-ink-1)]">Le technicien relit, valide, envoie.</span>
                        </p>
                        <div className="l-rise [--i:3] mt-10 flex flex-col sm:flex-row justify-center gap-3">
                            <MailtoLink href={TRIAL_MAILTO} className={`${btnPrimary} h-12 px-7 text-[15px]`}>Essai gratuit de 14 jours sur vos tickets</MailtoLink>
                            <MailtoLink href={DEMO_MAILTO} className={`${btnGhost} h-12 px-7 text-[15px]`}>Demander une démonstration</MailtoLink>
                        </div>
                        <p className="l-rise [--i:3] mt-4 text-[13px] text-[var(--l-ink-3)]">Sans engagement. Installé et réglé avec vous.</p>

                        <div className="l-rise [--i:4] relative mt-16 lg:mt-20 mx-auto max-w-[980px]">
                            <Image
                                src="/capture-glpi.webp"
                                alt="Ticket de support avec une réponse préparée par Tiqia en note interne, en attente de validation par le technicien"
                                width={1405}
                                height={855}
                                priority
                                className="l-shot w-full h-auto"
                            />
                            <Pill className="top-[14%] -right-3 lg:-right-8">Ticket reçu</Pill>
                            <Pill className="top-[48%] -right-3 lg:-right-8">Réponse prête, à valider</Pill>
                            <div className="flex sm:hidden justify-center gap-2 mt-4">
                                <span className="rounded-full bg-[var(--l-brand)] px-3 py-1 text-[12px] font-medium text-white">Ticket reçu</span>
                                <span className="rounded-full bg-[var(--l-brand)] px-3 py-1 text-[12px] font-medium text-white">Réponse prête, à valider</span>
                            </div>
                        </div>
                    </div>
                </section>

                {/* Pourquoi Tiqia */}
                <section className="px-6 md:px-8 py-20 lg:py-28 border-t border-[var(--l-line)]">
                    <div className="max-w-[1160px] mx-auto">
                        <Label>Pourquoi Tiqia</Label>
                        <Title light="Vos procédures existent déjà." strong="Tiqia les met dans chaque ticket." className="mt-5 max-w-[46rem] text-[32px] leading-[1.15] lg:text-[42px]" />
                        <p className="mt-6 max-w-[46rem] text-[17px] leading-[29px] text-[var(--l-ink-3)]">
                            Mots de passe, accès, messagerie, VPN. Ces demandes reviennent sans cesse et mobilisent vos techniciens sur des réponses déjà écrites quelque part.{" "}
                            <span className="font-medium text-[var(--l-ink-1)]">Tiqia lit les nouveaux tickets et prépare la réponse quand votre documentation couvre la demande.</span>
                        </p>

                        <Label muted className="mt-16">Ce que ça change pour votre service</Label>
                        <div className="mt-6 grid md:grid-cols-3 gap-10">
                            {BENEFITS.map((b) => (
                                <div key={b.title} className="border-t border-[var(--l-line-strong)] pt-5">
                                    <h3 className="text-[16px] font-semibold">{b.title}</h3>
                                    <p className="mt-2 text-[15px] leading-[25px] text-[var(--l-ink-3)]">{b.desc}</p>
                                </div>
                            ))}
                        </div>
                    </div>
                </section>

                {/* Comment ça marche */}
                <section id="fonctionnement" className="px-6 md:px-8 py-20 lg:py-28 bg-[var(--l-tint)]">
                    <div className="max-w-[1160px] mx-auto">
                        <Label>Comment ça fonctionne</Label>
                        <Title light="Une note interne en plus." strong="Rien à changer dans vos habitudes." className="mt-5 max-w-[46rem] text-[32px] leading-[1.15] lg:text-[42px]" />
                        <p className="mt-6 max-w-[44rem] text-[17px] leading-[29px] text-[var(--l-ink-3)]">
                            Tiqia travaille dans l&apos;outil que vos techniciens utilisent déjà. La suggestion apparaît dans le ticket, ils la relisent, l&apos;ajustent si besoin et l&apos;envoient.
                        </p>
                        <ol className="mt-14 grid md:grid-cols-3 gap-10">
                            {STEPS.map((s, i) => (
                                <li key={s.title}>
                                    <span className="l-display text-[32px] leading-none font-normal text-[var(--l-brand)]">{String(i + 1).padStart(2, "0")}</span>
                                    <h3 className="mt-3 text-[16px] font-semibold">{s.title}</h3>
                                    <p className="mt-2 text-[15px] leading-[25px] text-[var(--l-ink-3)]">{s.desc}</p>
                                </li>
                            ))}
                        </ol>
                        <figure className="mt-16 mx-auto max-w-[980px]">
                            <Image
                                src="/capture-jsm.webp"
                                alt="Demande de support avec une suggestion de réponse Tiqia en note interne"
                                width={1600}
                                height={946}
                                className="l-shot w-full h-auto bg-white"
                            />
                            <figcaption className="mt-4 text-center text-[13px] text-[var(--l-ink-3)]">Une demande réelle, la suggestion de Tiqia en note interne, à valider.</figcaption>
                        </figure>
                    </div>
                </section>

                {/* Confiance */}
                <section id="confiance" className="px-6 md:px-8 py-20 lg:py-28">
                    <div className="max-w-[1160px] mx-auto">
                        <Label>Un risque maîtrisé</Label>
                        <Title light="Le logiciel prépare." strong="Votre technicien décide." className="mt-5 text-[32px] leading-[1.15] lg:text-[42px]" />
                        <div className="mt-12 grid md:grid-cols-3 gap-10">
                            {TRUST.map((t) => (
                                <div key={t.title} className="border-t border-[var(--l-line-strong)] pt-5">
                                    <h3 className="text-[16px] font-semibold">{t.title}</h3>
                                    <p className="mt-2 text-[15px] leading-[25px] text-[var(--l-ink-3)]">{t.desc}</p>
                                </div>
                            ))}
                        </div>

                        <Label muted className="mt-20">Compatible avec</Label>
                        <div className="mt-6 grid md:grid-cols-3 gap-10">
                            {TOOLS.map((t) => (
                                <div key={t.title} className="border-t border-[var(--l-line)] pt-5">
                                    <h3 className="text-[16px] font-semibold">{t.title}</h3>
                                    <p className="mt-2 text-[15px] leading-[25px] text-[var(--l-ink-3)]">{t.desc}</p>
                                </div>
                            ))}
                        </div>
                    </div>
                </section>

                {/* Tarifs */}
                <section className="px-6 md:px-8 pb-20 lg:pb-28">
                    <div className="max-w-[1160px] mx-auto">
                        <Label>Tarifs</Label>
                        <Title light="Un prix fixe." strong="Techniciens illimités." className="mt-5 text-[32px] leading-[1.15] lg:text-[42px]" />
                        <div className="mt-12 grid md:grid-cols-2 gap-6">
                            {PLANS.map((p) => (
                                <div
                                    key={p.name}
                                    className={`rounded-[14px] p-8 ${p.recommended ? "border-2 border-[var(--l-brand)] bg-[var(--l-tint)]" : "border border-[var(--l-line)] bg-white"}`}
                                >
                                    <div className="flex items-center justify-between gap-4">
                                        <p className="l-label text-[var(--l-ink-1)]">{p.name}</p>
                                        {p.recommended && <p className="l-label text-[var(--l-brand)]">Recommandé</p>}
                                    </div>
                                    <p className="mt-6 flex items-baseline gap-2">
                                        <span className="l-display text-[52px] leading-none font-normal text-[var(--l-brand)]">{p.price}</span>
                                        <span className="text-[14px] text-[var(--l-ink-3)]">HT par an</span>
                                    </p>
                                    <p className="mt-2 text-[14px] text-[var(--l-ink-3)]">{p.monthly}</p>
                                    <p className="mt-6 text-[15px] leading-[25px] text-[var(--l-ink-3)]">{p.desc}</p>
                                    <MailtoLink href={TRIAL_MAILTO} className={`${p.recommended ? btnPrimary : btnGhost} mt-8 w-full h-12 text-[15px]`}>Démarrer l&apos;essai gratuit</MailtoLink>
                                </div>
                            ))}
                        </div>
                        <p className="mt-6 max-w-[52rem] text-[13px] leading-[21px] text-[var(--l-ink-3)]">
                            Prix hors taxes. Maintenance et mises à jour incluses dans l&apos;abonnement, communes à tous les clients. Les développements spécifiques sont facturés à part.{" "}
                            <Link href="/tarifs" className={`${navLink} underline underline-offset-4`}>Détail des offres et prérequis</Link>
                        </p>
                    </div>
                </section>

                <CtaBand />
            </main>

            <MarketingFooter />
        </div>
    )
}
