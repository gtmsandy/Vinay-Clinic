import { NextIntlClientProvider } from "next-intl";
import { getMessages, setRequestLocale } from "next-intl/server";
import { notFound } from "next/navigation";
import { OfflineBanner } from "@/components/layout/OfflineBanner";
import { AppProviders } from "@/components/providers/AppProviders";
import { routing } from "@/i18n/routing";

export function generateStaticParams() {
  return routing.locales.map((locale) => ({ locale }));
}

export default async function LocaleLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  if (!routing.locales.includes(locale as "en" | "ne")) {
    notFound();
  }
  setRequestLocale(locale);
  const messages = await getMessages();

  return (
    <AppProviders>
      <NextIntlClientProvider locale={locale} messages={messages}>
        <div lang={locale}>
          <OfflineBanner />
          {children}
        </div>
      </NextIntlClientProvider>
    </AppProviders>
  );
}
