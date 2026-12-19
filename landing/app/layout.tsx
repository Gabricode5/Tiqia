import type { Metadata } from "next";
import { Instrument_Sans, Schibsted_Grotesk } from "next/font/google";
import { LocaleProvider } from "@/lib/i18n/LocaleContext";
import { BRAND_NAME, SITE_URL } from "@/lib/brand";
import { JsonLd } from "@/components/JsonLd";
import { MotionProvider } from "@/components/Reveal";
import { OG_IMAGE, SITE_DESCRIPTION, SITE_TITLE, organizationJsonLd, softwareJsonLd, websiteJsonLd } from "@/lib/seo";
import "./globals.css";

// Deux familles seulement pour tout le site (skill design, passe premium 2026-12-19) :
// Schibsted Grotesk pour les titres, Instrument Sans pour le texte (pages légales comprises).
// Aucun italique. Le code et les empreintes utilisent la police mono du système.
const text = Instrument_Sans({
  variable: "--font-text",
  subsets: ["latin"],
  display: "swap",
});

const display = Schibsted_Grotesk({
  variable: "--font-display",
  subsets: ["latin"],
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
          <MotionProvider>{children}</MotionProvider>
        </LocaleProvider>
      </body>
    </html>
  );
}
