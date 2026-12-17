import { useTranslations } from "next-intl";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function FutureModuleNotice({
  moduleTitle,
  targetPhase,
}: {
  moduleTitle: string;
  targetPhase: string;
}) {
  const t = useTranslations("phaseNotice");
  return (
    <Card className="border-dashed">
      <CardHeader className="flex flex-wrap items-center justify-between gap-2">
        <CardTitle>{moduleTitle}</CardTitle>
        <Badge tone="info">
          {t("notImplementedBadge")} ({targetPhase})
        </Badge>
      </CardHeader>
      <CardContent className="space-y-2 text-muted">
        <p className="font-medium text-foreground">{t("notImplementedTitle")}</p>
        <p>{t("notImplementedBody")}</p>
      </CardContent>
    </Card>
  );
}
