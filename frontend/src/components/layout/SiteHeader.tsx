import Link from "next/link";
import { useLocale, useTranslations } from "next-intl";
import { Leaf } from "lucide-react";

export function SiteHeader({ currentPath = "" }: { currentPath?: string }) {
  const t = useTranslations();
  const locale = useLocale();
  const otherLocale = locale === "en" ? "ne" : "en";
  const normalizedPath = currentPath.startsWith("/") ? currentPath : `/${currentPath}`;
  const switchHref = `/${otherLocale}${normalizedPath === "/" ? "" : normalizedPath}`;

  return (
    <header className="border-b border-border bg-surface">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3">
        <Link
          href={`/${locale}`}
          className="flex min-h-[44px] items-center gap-2.5 text-primary"
        >
          <Leaf className="h-6 w-6 shrink-0" aria-hidden="true" />
          <div>
            <span className="block text-xl font-bold leading-none text-foreground">
              {t("brand.name")}
            </span>
            <span className="block text-xs text-muted">{t("brand.subtitle")}</span>
          </div>
        </Link>

        <nav aria-label="Primary" className="flex flex-wrap items-center gap-2">
          <Link
            href={`/${locale}/about`}
            className="inline-flex min-h-[44px] items-center rounded-lg px-3 text-sm font-medium text-foreground hover:bg-sage-soft"
          >
            {t("nav.about")}
          </Link>
          <Link
            href={`/${locale}/services`}
            className="inline-flex min-h-[44px] items-center rounded-lg px-3 text-sm font-medium text-foreground hover:bg-sage-soft"
          >
            {t("nav.services")}
          </Link>
          <Link
            href={`/${locale}/hours`}
            className="inline-flex min-h-[44px] items-center rounded-lg px-3 text-sm font-medium text-foreground hover:bg-sage-soft"
          >
            {t("nav.hours")}
          </Link>
          <Link
            href={`/${locale}/contact`}
            className="inline-flex min-h-[44px] items-center rounded-lg px-3 text-sm font-medium text-foreground hover:bg-sage-soft"
          >
            {t("nav.contact")}
          </Link>
          <Link
            href={`/${locale}/emergency`}
            className="inline-flex min-h-[44px] items-center rounded-lg px-3 text-sm font-medium text-danger hover:bg-danger-bg"
          >
            {t("nav.emergency")}
          </Link>
          <Link
            href={switchHref}
            className="inline-flex min-h-[44px] items-center rounded-lg border border-border px-3 text-sm font-semibold text-foreground hover:bg-sage-soft"
          >
            {t("nav.languageToggle")}
          </Link>
          <Link
            href={`/${locale}/patient-login`}
            className="inline-flex min-h-[44px] items-center rounded-lg bg-primary px-4 text-sm font-semibold text-primary-foreground hover:bg-[#274938]"
          >
            {t("nav.patientLogin")}
          </Link>
          <Link
            href={`/${locale}/doctor-login`}
            className="inline-flex min-h-[44px] items-center rounded-lg border border-primary px-4 text-sm font-semibold text-primary hover:bg-sage-soft"
          >
            {t("nav.doctorLogin")}
          </Link>
        </nav>
      </div>
    </header>
  );
}
