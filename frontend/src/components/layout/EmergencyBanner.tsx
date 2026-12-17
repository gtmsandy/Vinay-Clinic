import { useTranslations } from "next-intl";
import { Alert } from "@/components/ui/alert";

export function EmergencyBanner() {
  const t = useTranslations("emergency");
  return (
    <Alert variant="warning" title={t("bannerTitle")}>
      <p>{t("bannerBody")}</p>
    </Alert>
  );
}
