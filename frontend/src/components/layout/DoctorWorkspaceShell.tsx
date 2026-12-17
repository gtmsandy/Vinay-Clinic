import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
import {
  CalendarDays,
  ClipboardList,
  LayoutDashboard,
  MessageSquare,
  Package,
  Pill,
  Receipt,
  Settings,
  Users,
} from "lucide-react";

export function DoctorWorkspaceShell({
  children,
  activeSection,
}: {
  children: React.ReactNode;
  activeSection:
    | "dashboard"
    | "appointments"
    | "patients"
    | "consultations"
    | "prescriptions"
    | "messages"
    | "billing"
    | "inventory"
    | "settings";
}) {
  const t = useTranslations("doctorNav");
  const locale = useLocale();

  const items = [
    { id: "dashboard", label: t("dashboard"), href: `/${locale}/doctor/dashboard`, icon: LayoutDashboard },
    { id: "appointments", label: t("appointments"), href: `/${locale}/doctor/appointments`, icon: CalendarDays },
    { id: "patients", label: t("patients"), href: `/${locale}/doctor/patients`, icon: Users },
    { id: "consultations", label: t("consultations"), href: `/${locale}/doctor/consultations`, icon: ClipboardList },
    { id: "prescriptions", label: t("prescriptions"), href: `/${locale}/doctor/prescriptions`, icon: Pill },
    { id: "messages", label: t("messages"), href: `/${locale}/doctor/messages`, icon: MessageSquare },
    { id: "billing", label: t("billing"), href: `/${locale}/doctor/billing`, icon: Receipt },
    { id: "inventory", label: t("inventory"), href: `/${locale}/doctor/inventory`, icon: Package },
    { id: "settings", label: t("settings"), href: `/${locale}/doctor/settings`, icon: Settings },
  ] as const;

  return (
    <div className="min-h-screen bg-background lg:grid lg:grid-cols-[256px_1fr]">
      <aside className="border-b border-border bg-surface p-4 lg:border-b-0 lg:border-r">
        <div className="mb-4 flex items-center justify-between">
          <Link href={`/${locale}`} className="text-lg font-bold text-primary">
            Vinay Doctor Workspace
          </Link>
        </div>
        <nav aria-label="Doctor Workspace Navigation" className="grid grid-cols-2 gap-1.5 sm:grid-cols-3 lg:grid-cols-1">
          {items.map((item) => {
            const Icon = item.icon;
            const active = activeSection === item.id;
            return (
              <Link
                key={item.id}
                href={item.href}
                className={`flex min-h-[44px] items-center gap-2.5 rounded-lg px-3 text-sm font-medium ${
                  active
                    ? "bg-primary text-primary-foreground"
                    : "text-foreground hover:bg-sage-soft"
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>
      </aside>

      <main className="p-4 sm:p-6 lg:p-8">{children}</main>
    </div>
  );
}
