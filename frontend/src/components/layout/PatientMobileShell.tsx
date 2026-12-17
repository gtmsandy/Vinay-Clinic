import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
import { Calendar, FileText, Home, MessageCircle, User } from "lucide-react";

export function PatientMobileShell({
  children,
  activeTab,
}: {
  children: React.ReactNode;
  activeTab: "home" | "visits" | "records" | "profile";
}) {
  const t = useTranslations("patientNav");
  const locale = useLocale();

  const tabs = [
    { id: "home", label: t("home"), href: `/${locale}/patient/home`, icon: Home },
    { id: "visits", label: t("visits"), href: `/${locale}/patient/visits`, icon: Calendar },
    { id: "records", label: t("records"), href: `/${locale}/patient/records`, icon: FileText },
    { id: "profile", label: t("profile"), href: `/${locale}/patient/profile`, icon: User },
  ] as const;

  return (
    <div className="min-h-screen bg-background pb-24">
      <header className="border-b border-border bg-surface px-4 py-3">
        <div className="mx-auto flex max-w-3xl items-center justify-between">
          <Link href={`/${locale}`} className="text-lg font-bold text-primary">
            Vinay · Patient Portal
          </Link>
          <Link
            href={`/${locale}/patient/visits`}
            className="inline-flex min-h-[44px] items-center gap-2 rounded-lg bg-accent px-3.5 text-sm font-semibold text-foreground"
          >
            <MessageCircle className="h-4 w-4" aria-hidden="true" />
            <span>{t("askDoctor")}</span>
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-3xl space-y-6 px-4 py-6">{children}</main>

      <nav
        aria-label="Patient Navigation"
        className="fixed inset-x-0 bottom-0 z-30 border-t border-border bg-surface"
      >
        <div className="mx-auto grid max-w-3xl grid-cols-4">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <Link
                key={tab.id}
                href={tab.href}
                className={`flex min-h-[56px] flex-col items-center justify-center gap-1 text-xs font-medium ${
                  active ? "bg-sage-soft text-primary" : "text-muted hover:text-foreground"
                }`}
              >
                <Icon className="h-5 w-5" aria-hidden="true" />
                <span>{tab.label}</span>
              </Link>
            );
          })}
        </div>
      </nav>
    </div>
  );
}
