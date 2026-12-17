import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex min-h-[44px] min-w-[44px] items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-base font-medium transition-colors disabled:pointer-events-none disabled:opacity-50",
  {
    variants: {
      variant: {
        primary: "bg-primary text-primary-foreground hover:bg-[#274938]",
        secondary: "border border-border bg-surface text-foreground hover:bg-sage-soft",
        accent: "bg-accent text-foreground hover:bg-[#a98451]",
        ghost: "text-foreground hover:bg-sage-soft",
        danger: "bg-danger text-white hover:bg-[#911b12]",
      },
      size: {
        default: "min-h-[44px] px-4 py-2.5",
        lg: "min-h-[48px] px-6 py-3 text-lg",
        sm: "min-h-[44px] px-3 py-2 text-sm",
      },
    },
    defaultVariants: {
      variant: "primary",
      size: "default",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => (
    <button
      ref={ref}
      className={cn(buttonVariants({ variant, size, className }))}
      {...props}
    />
  )
);
Button.displayName = "Button";
