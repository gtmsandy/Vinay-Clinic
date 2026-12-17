import { useTranslations } from "next-intl";
import { AuthLoginCard } from "@/components/auth/AuthLoginCard";
import { EmergencyBanner } from "@/components/layout/EmergencyBanner";
import { SiteHeader } from "@/components/layout/SiteHeader";

export default function PatientLoginPage() {
  const t = useTranslations("auth");
  return (
    <div className="min-h-screen bg-background">
      <SiteHeader currentPath="/patient-login" />
      <main className="mx-auto max-w-4xl space-y-6 px-4 py-8">
        <EmergencyBanner />
        <AuthLoginCard
          mode="patient"
          title={t("patientLoginTitle")}
          subtitle={t("patientLoginSubtitle")}
        />
      </main>
    </div>
  );
}
