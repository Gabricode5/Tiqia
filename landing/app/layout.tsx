import type { Metadata } from "next";
import { Geist, Geist_Mono, IBM_Plex_Mono, IBM_Plex_Sans, Inter, Roboto } from "next/font/google";
import { LocaleProvider } from "@/lib/i18n/LocaleContext";
import { BRAND_NAME, SITE_URL } from "@/lib/brand";
import { JsonLd } from "@/components/JsonLd";
import { OG_IMAGE, SITE_DESCRIPTION, SITE_TITLE, organizationJsonLd, softwareJsonLd, websiteJsonLd } from "@/lib/seo";
import "./globals.css";

const roboto = Roboto({ subsets: ['latin'], variable: '--font-sans' });

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

// Familles de la page d'accueil (calme, exacte), appliquées via la classe .landing.
const plexSans = IBM_Plex_Sans({
  variable: "--font-plex-sans",
  subsets: ["latin"],
  weight: ["400", "500"],
});

// Police de la charte Tiqia (plaquette v11), appliquée via la classe .landing.
const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
  weight: ["300", "400", "500", "600", "700"],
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
        className={`${geistSans.variable} ${geistMono.variable} ${plexSans.variable} ${plexMono.variable} ${inter.variable} antialiased`}
      >
        <JsonLd data={[organizationJsonLd, websiteJsonLd, softwareJsonLd]} />
        <LocaleProvider>
          {children}
        </LocaleProvider>
      </body>
    </html>
  );
}
