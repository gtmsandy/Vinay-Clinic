import { useTranslations } from "next-intl";
import { EmergencyBanner } from "@/components/layout/EmergencyBanner";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function EmergencyPage() {
  const t = useTranslations("publicPages");
  return (
    <div className="min-h-screen bg-background">
      <SiteHeader currentPath="/emergency" />
      <main className="mx-auto max-w-4xl space-y-6 px-4 py-8">
        <EmergencyBanner />
        <Card>
          <CardHeader>
            <CardTitle>{t("emergencyTitle")}</CardTitle>
          </CardHeader>
          <CardContent className="text-muted">{t("emergencyBody")}</CardContent>
        </Card>
      </main>
    </div>
  );
}
