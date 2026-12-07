import { NextResponse } from "next/server"
import type { NextRequest } from "next/server"
import { IS_MARKETING_SITE } from "@/lib/deploymentMode"

// Relais de l'IP réelle du navigateur vers le backend (audit sécurité 2026-12-05).
// Le proxy de Render AJOUTE l'IP de connexion à la fin de X-Forwarded-For sans effacer ce
// que le navigateur a envoyé : seule l'entrée la plus à droite est fiable. Les appels
// /api/* sont ensuite relayés au backend par ce serveur, que le backend voit comme
// client : on lui passe donc l'IP du navigateur dans un en-tête dédié, signé par un secret
// partagé (INTERNAL_PROXY_SECRET, même valeur des deux côtés). Cf. backend/dependencies.py
// ::get_client_ip.
export const CLIENT_IP_HEADER = "x-tiqia-client-ip"
export const PROXY_SECRET_HEADER = "x-tiqia-proxy-secret"

export function clientIpFromForwardedFor(value: string | null): string | null {
    if (!value) return null
    const hops = value.split(",").map((h) => h.trim()).filter(Boolean)
    return hops.length ? hops[hops.length - 1] : null
}

function relayApiRequest(request: NextRequest) {
    const headers = new Headers(request.headers)
    // Jamais transmis tels quels : un navigateur pourrait les forger.
    headers.delete(CLIENT_IP_HEADER)
    headers.delete(PROXY_SECRET_HEADER)
    const secret = process.env.INTERNAL_PROXY_SECRET
    const clientIp = clientIpFromForwardedFor(request.headers.get("x-forwarded-for"))
    if (secret && clientIp) {
        headers.set(CLIENT_IP_HEADER, clientIp)
        headers.set(PROXY_SECRET_HEADER, secret)
    }
    return NextResponse.next({ request: { headers } })
}

export function proxy(request: NextRequest) {
    const authToken = request.cookies.get("auth_token")?.value
    const pathname = request.nextUrl.pathname

    // Appels API relayés au backend : aucune redirection ici (le backend gère l'auth),
    // seulement le relais de l'IP. Traité avant toute logique de pages.
    if (pathname.startsWith("/api/")) {
        return relayApiRequest(request)
    }

    // Séparation site vitrine / instance client (2026-08-15) : en mode instance, la racine
    // ne doit JAMAIS servir la landing marketing SmartTicket ("Essayer gratuitement",
    // "Propulsé par Mistral AI"...) à un client final — inacceptable pour la cible secteur
    // régulé. Redirige vers l'app cliente (chat invité, déjà public ci-dessous) AVANT même
    // d'atteindre la logique de routes publiques : traité en premier, jamais contournable.
    if (pathname === "/" && !IS_MARKETING_SITE) {
        return NextResponse.redirect(new URL("/chat", request.url))
    }

    // Tout fichier statique servi depuis public/ (logo, images, polices...) doit être
    // public, quel que soit son nom — jamais couvert par la liste des routes ci-dessous,
    // qui ne concerne que des pages Next.js. Repéré par extension plutôt que par nom
    // explicite : une vraie page App Router n'a jamais de point dans son dernier segment
    // (contrairement à "/logo.png"), donc ce test ne peut pas laisser passer une page par
    // erreur. Sans ça, un visiteur anonyme reçoit une redirection HTML vers /login à la
    // place du fichier demandé (leçon apprise en prod : /logo_smartticket.png renvoyait un
    // 307 au lieu de l'image, exactement le même bug de fond que /verify-email plus tôt).
    const isStaticAsset = /\.[a-zA-Z0-9]+$/.test(pathname)

    const isPublicPath =
        isStaticAsset ||
        pathname === "/" ||
        pathname === "/login" ||
        pathname === "/sign-up" ||
        pathname === "/forgot-password" ||
        pathname === "/verify-email" ||
        pathname === "/reset-password" ||
        pathname === "/setup" ||
        pathname === "/chat" ||
        pathname.startsWith("/_next") ||
        pathname.startsWith("/static")

    if (!isPublicPath && !authToken) {
        return NextResponse.redirect(new URL("/login", request.url))
    }

    if (authToken && pathname === "/login") {
        return NextResponse.redirect(new URL("/dashboard", request.url))
    }

    return NextResponse.next()
}

export const config = {
    matcher: [
        // /api inclus (relais de l'IP réelle vers le backend, cf. relayApiRequest).
        "/((?!_next/static|_next/image|favicon.ico).*)",
    ],
}
