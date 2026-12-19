import type { Metadata } from "next";
import { Instrument_Sans, Newsreader } from "next/font/google";
import { LocaleProvider } from "@/lib/i18n/LocaleContext";
import { BRAND_NAME, SITE_URL } from "@/lib/brand";
import { JsonLd } from "@/components/JsonLd";
import { OG_IMAGE, SITE_DESCRIPTION, SITE_TITLE, organizationJsonLd, softwareJsonLd, websiteJsonLd } from "@/lib/seo";
import "./globals.css";

// Deux familles seulement pour tout le site (skill design, passe premium 2026-12-19) :
// Newsreader pour les titres, Instrument Sans pour le texte (pages légales comprises).
// Le code et les empreintes utilisent la police mono du système : aucun fichier à charger.
const text = Instrument_Sans({
  variable: "--font-text",
  subsets: ["latin"],
  display: "swap",
});

const display = Newsreader({
  variable: "--font-display",
  subsets: ["latin"],
  style: ["normal", "italic"],
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: {
    default: SITE_TITLE,
    template: `%s | ${BRAND_NAME}`,
  },
  description: SITE_DESCRIPTION,
  applicationName: BRAND_NAME,
  keywords: [
    "GLPI",
    "IA GLPI",
    "suggestion de réponse GLPI",
    "GLPI communautaire",
    "alternative GLPI AI",
    "helpdesk",
    "support informatique niveau 1",
    "on-premise",
    "Mistral",
  ],
  openGraph: {
    type: "website",
    locale: "fr_FR",
    url: SITE_URL,
    siteName: BRAND_NAME,
    title: SITE_TITLE,
    description: SITE_DESCRIPTION,
    images: [{ url: OG_IMAGE, alt: `${BRAND_NAME} pour GLPI` }],
  },
  twitter: {
    card: "summary_large_image",
    title: SITE_TITLE,
    description: SITE_DESCRIPTION,
    images: [OG_IMAGE],
  },
  robots: { index: true, follow: true },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fr" className={`${text.variable} ${display.variable}`} suppressHydrationWarning>
      <body suppressHydrationWarning
        className="antialiased"
      >
        <JsonLd data={[organizationJsonLd, websiteJsonLd, softwareJsonLd]} />
        <LocaleProvider>
          {children}
        </LocaleProvider>
      </body>
    </html>
  );
}
