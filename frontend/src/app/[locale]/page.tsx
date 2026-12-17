import Link from "next/link";
import { getTranslations } from "next-intl/server";
import { CalendarCheck, ShieldCheck, Smartphone } from "lucide-react";
import { EmergencyBanner } from "@/components/layout/EmergencyBanner";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchBackendHealth, fetchPublicClinicInfo } from "@/lib/api";

export default async function HomePage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  const t = await getTranslations();
  const [clinicInfo, backendHealth] = await Promise.all([
    fetchPublicClinicInfo(),
    fetchBackendHealth(),
  ]);

  return (
    <div className="min-h-screen bg-background">
      <SiteHeader currentPath="" />

      <main className="mx-auto max-w-6xl space-y-8 px-4 py-8">
        <EmergencyBanner />

        <section className="rounded-2xl border border-border bg-surface p-6 sm:p-10">
          <div className="flex flex-wrap items-center gap-2 pb-4">
            <Badge tone="neutral">{t("brand.location")}</Badge>
            <Badge tone={backendHealth?.status === "ok" ? "success" : "warning"}>
              API: {backendHealth?.status === "ok" ? "Connected" : "Offline / Not Started"}
            </Badge>
          </div>

          <h1 className="max-w-3xl text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            {clinicInfo?.name ? `${clinicInfo.name} — ` : ""}
            {t("home.heroTitle")}
          </h1>
          <p className="mt-4 max-w-2xl text-lg text-muted">
            {t("home.heroDescription")}
          </p>

          <div className="mt-6 flex flex-wrap gap-3">
            <Link
              href={`/${locale}/patient-login`}
              className="inline-flex min-h-[48px] items-center rounded-lg bg-primary px-6 text-base font-semibold text-primary-foreground hover:bg-[#274938]"
            >
              {t("home.ctaPatient")}
            </Link>
            <Link
              href={`/${locale}/doctor-login`}
              className="inline-flex min-h-[48px] items-center rounded-lg border border-primary px-6 text-base font-semibold text-primary hover:bg-sage-soft"
            >
              {t("home.ctaDoctor")}
            </Link>
          </div>
        </section>

        <Alert variant="info" title="Phase 1 Foundation Status">
          <p>{t("home.statusNotice")}</p>
        </Alert>

        <section className="grid gap-4 md:grid-cols-3">
          <Card>
            <CardHeader>
              <Smartphone className="mb-2 h-6 w-6 text-primary" aria-hidden="true" />
              <CardTitle>{t("home.card1Title")}</CardTitle>
            </CardHeader>
            <CardContent className="text-muted">{t("home.card1Body")}</CardContent>
          </Card>
          <Card>
            <CardHeader>
              <ShieldCheck className="mb-2 h-6 w-6 text-primary" aria-hidden="true" />
              <CardTitle>{t("home.card2Title")}</CardTitle>
            </CardHeader>
            <CardContent className="text-muted">{t("home.card2Body")}</CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CalendarCheck className="mb-2 h-6 w-6 text-primary" aria-hidden="true" />
              <CardTitle>{t("home.card3Title")}</CardTitle>
            </CardHeader>
            <CardContent className="text-muted">{t("home.card3Body")}</CardContent>
          </Card>
        </section>

        <footer className="flex flex-wrap items-center justify-between gap-4 border-t border-border pt-6 text-sm text-muted">
          <p>{t("brand.name")} · {t("brand.subtitle")}</p>
          <div className="flex flex-wrap gap-4">
            <Link href={`/${locale}/privacy`} className="underline hover:text-foreground">
              {t("publicPages.privacyTitle")}
            </Link>
            <Link href={`/${locale}/emergency`} className="underline hover:text-foreground">
              {t("nav.emergency")}
            </Link>
          </div>
        </footer>
      </main>
    </div>
  );
}
