import { useTranslations } from "next-intl";
import { AuthLoginCard } from "@/components/auth/AuthLoginCard";
import { SiteHeader } from "@/components/layout/SiteHeader";

export default function DoctorLoginPage() {
  const t = useTranslations("auth");
  return (
    <div className="min-h-screen bg-background">
      <SiteHeader currentPath="/doctor-login" />
      <main className="mx-auto max-w-4xl space-y-6 px-4 py-8">
        <AuthLoginCard
          mode="doctor"
          title={t("doctorLoginTitle")}
          subtitle={t("doctorLoginSubtitle")}
        />
      </main>
    </div>
  );
}
