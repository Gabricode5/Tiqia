import type { Metadata } from "next";
import { Geist_Mono, IBM_Plex_Mono, Inter, Newsreader, Roboto } from "next/font/google";
import { LocaleProvider } from "@/lib/i18n/LocaleContext";
import { BRAND_NAME, SITE_URL } from "@/lib/brand";
import { JsonLd } from "@/components/JsonLd";
import { OG_IMAGE, SITE_DESCRIPTION, SITE_TITLE, organizationJsonLd, softwareJsonLd, websiteJsonLd } from "@/lib/seo";
import "./globals.css";

const roboto = Roboto({ subsets: ['latin'], variable: '--font-sans' });

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

// Police de la charte Tiqia (plaquette v11), appliquée via la classe .landing.
const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
  weight: ["300", "400", "500", "600", "700"],
});

// Police des titres du site (décision de Gab, 2026-12-19) : serif éditoriale, mot clé en italique.
const newsreader = Newsreader({
  variable: "--font-newsreader",
  subsets: ["latin"],
  style: ["normal", "italic"],
  axes: ["opsz"],
});

const plexMono = IBM_Plex_Mono({
  variable: "--font-plex-mono",
  subsets: ["latin"],
  weight: ["400"],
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
    <html lang="fr" className={roboto.variable} suppressHydrationWarning>
      <body suppressHydrationWarning
        className={`${geistMono.variable} ${plexMono.variable} ${inter.variable} ${newsreader.variable} antialiased`}
      >
        <JsonLd data={[organizationJsonLd, websiteJsonLd, softwareJsonLd]} />
        <LocaleProvider>
          {children}
        </LocaleProvider>
      </body>
    </html>
  );
}
