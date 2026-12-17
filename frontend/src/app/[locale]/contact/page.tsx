import { useTranslations } from "next-intl";
import { SiteHeader } from "@/components/layout/SiteHeader";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function ContactPage() {
  const t = useTranslations("publicPages");
  return (
    <div className="min-h-screen bg-background">
      <SiteHeader currentPath="/contact" />
      <main className="mx-auto max-w-4xl px-4 py-8">
        <Card>
          <CardHeader>
            <CardTitle>{t("contactTitle")}</CardTitle>
          </CardHeader>
          <CardContent className="text-muted">{t("contactBody")}</CardContent>
        </Card>
      </main>
    </div>
  );
}
