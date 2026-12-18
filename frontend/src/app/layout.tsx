import type { Metadata, Viewport } from "next";
import "./globals.css";
import { BRAND } from "@/lib/branding";

export const metadata: Metadata = {
  title: BRAND.publicName,
  description:
    "Bilingual patient care platform for Vinay Ayurved Pharmacy and Clinic in Nepal.",
  openGraph: {
    title: BRAND.publicName,
    description: "Bilingual patient care platform for Nepal.",
    type: "website",
  },
  manifest: "/manifest.json",
};

export const viewport: Viewport = {
  themeColor: "#315B46",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
