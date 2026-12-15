// Téléchargement public de Tiqia pour GLPI (stockage objet Scaleway, Paris).
//
// La version servie se lit À L'EXÉCUTION dans latest.json, que publie
// connectors/glpi/packaging/publier.sh : publier une version ne demande pas de redéployer
// le site. Variables du service Render (figées au BUILD, cf. offers.ts) :
//   NEXT_PUBLIC_DOWNLOAD_BASE_URL  adresse publique du bucket, défaut https://telechargement.tiqia.fr
//   NEXT_PUBLIC_GLPI_VERSION       version affichée si latest.json est injoignable, défaut 1.1.0
export const DOWNLOAD_BASE_URL = (
    process.env.NEXT_PUBLIC_DOWNLOAD_BASE_URL?.trim() || "https://telechargement.tiqia.fr"
).replace(/\/+$/, "")

const FALLBACK_VERSION = /^\d+\.\d+\.\d+$/.test(process.env.NEXT_PUBLIC_GLPI_VERSION?.trim() ?? "")
    ? process.env.NEXT_PUBLIC_GLPI_VERSION!.trim()
    : "1.1.0"

export type Release = {
    version: string
    file: string
    url: string
    size: number | null      // octets
    sha256: string | null
}

export function releaseFor(version: string): Release {
    const file = `tiqia-glpi-${version}.zip`
    return { version, file, url: `${DOWNLOAD_BASE_URL}/${file}`, size: null, sha256: null }
}

export const FALLBACK_RELEASE = releaseFor(FALLBACK_VERSION)

// latest.json est une donnée externe : on n'en garde que des champs au format attendu, et
// l'adresse est toujours reconstruite sur DOWNLOAD_BASE_URL (jamais un lien arbitraire).
export async function fetchLatestRelease(signal?: AbortSignal): Promise<Release | null> {
    try {
        const res = await fetch(`${DOWNLOAD_BASE_URL}/latest.json`, { cache: "no-store", signal })
        if (!res.ok) return null
        const data: unknown = await res.json()
        if (!data || typeof data !== "object") return null
        const d = data as Record<string, unknown>
        if (typeof d.version !== "string" || !/^\d+\.\d+\.\d+$/.test(d.version)) return null
        const release = releaseFor(d.version)
        return {
            ...release,
            size: typeof d.size === "number" && d.size > 0 ? d.size : null,
            sha256: typeof d.sha256 === "string" && /^[0-9a-f]{64}$/.test(d.sha256) ? d.sha256 : null,
        }
    } catch {
        return null
    }
}

export function installCommand(r: Release): string {
    const dir = r.file.replace(/\.zip$/, "")
    return `curl -fLO ${r.url} && unzip ${r.file} && cd ${dir} && ./install.sh`
}
