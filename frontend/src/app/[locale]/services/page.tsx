import { useTranslations } from "next-intl";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function ServicesPage() {
  const t = useTranslations("publicPages");
  return (
    <div className="min-h-screen bg-background">
      <SiteHeader currentPath="/services" />
      <main className="mx-auto max-w-4xl px-4 py-8">
        <Card>
          <CardHeader>
            <CardTitle>{t("servicesTitle")}</CardTitle>
          </CardHeader>
          <CardContent className="text-muted">{t("servicesBody")}</CardContent>
        </Card>
      </main>
    </div>
  );
}
