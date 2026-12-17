// Données structurées schema.org (JSON-LD), rendues dans le HTML statique.
// Composant serveur : aucun JS client, lisible par les moteurs et les assistants de recherche.
// Le remplacement de "<" évite qu'un contenu ferme la balise <script> prématurément.
export function JsonLd({ data }: { data: Record<string, unknown> | Record<string, unknown>[] }) {
    return (
        <script
            type="application/ld+json"
            dangerouslySetInnerHTML={{ __html: JSON.stringify(data).replace(/</g, "\\u003c") }}
        />
    )
}
