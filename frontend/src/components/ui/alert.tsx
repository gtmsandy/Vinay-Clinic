import * as React from "react";
import { AlertTriangle, CheckCircle2, Info } from "lucide-react";
import { cn } from "@/lib/utils";

const VARIANTS = {
  info: {
    box: "border-info/30 bg-info-bg text-foreground",
    icon: Info,
    iconColor: "text-info",
  },
  warning: {
    box: "border-warning/30 bg-warning-bg text-foreground",
    icon: AlertTriangle,
    iconColor: "text-warning",
  },
  danger: {
    box: "border-danger/30 bg-danger-bg text-foreground",
    icon: AlertTriangle,
    iconColor: "text-danger",
  },
  success: {
    box: "border-success/30 bg-success-bg text-foreground",
    icon: CheckCircle2,
    iconColor: "text-success",
  },
} as const;

export function Alert({
  variant = "info",
  title,
  children,
  className,
}: {
  variant?: keyof typeof VARIANTS;
  title: string;
  children: React.ReactNode;
  className?: string;
}) {
  const cfg = VARIANTS[variant];
  const Icon = cfg.icon;
  return (
    <div
      role="status"
      className={cn("flex gap-3 rounded-xl border p-4", cfg.box, className)}
    >
      <Icon className={cn("mt-0.5 h-5 w-5 shrink-0", cfg.iconColor)} aria-hidden="true" />
      <div className="space-y-1 text-sm sm:text-base">
        <p className="font-semibold">{title}</p>
        <div>{children}</div>
      </div>
    </div>
  );
}
