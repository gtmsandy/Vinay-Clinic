import type { Metadata, Viewport } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Vinay — Ayurvedic Clinic & Patient Care",
  description:
    "Bilingual Ayurvedic clinic management and patient care platform for Nepal.",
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
