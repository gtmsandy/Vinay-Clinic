import { useTranslations } from "next-intl";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function PrivacyPage() {
  const t = useTranslations("publicPages");
  return (
    <div className="min-h-screen bg-background">
      <SiteHeader currentPath="/privacy" />
      <main className="mx-auto max-w-4xl px-4 py-8">
        <Card>
          <CardHeader className="flex flex-wrap items-center justify-between gap-2">
            <CardTitle>{t("privacyTitle")}</CardTitle>
            <Badge tone="warning">Legal Review Required</Badge>
          </CardHeader>
          <CardContent className="text-muted">{t("privacyBody")}</CardContent>
        </Card>
      </main>
    </div>
  );
}
