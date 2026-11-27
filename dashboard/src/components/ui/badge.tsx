import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

/* shadcn-style Badge — cva variants; state colours are tinted 10-14% fills
   with full-alpha text, per the color-mix/tint rule. */

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-[11px] font-medium tracking-tight ring-1",
  {
    variants: {
      variant: {
        default: "bg-raised text-fg-muted ring-line",
        accent:  "bg-accent-dim text-accent ring-accent/30",
        success: "bg-success-dim text-success ring-success/25",
        danger:  "bg-danger-dim text-danger ring-danger/25",
        warning: "bg-warning-dim text-warning ring-warning/25",
        info:    "bg-info-dim text-info ring-info/25",
        outline: "text-fg-muted ring-line",
      },
    },
    defaultVariants: { variant: "default" },
  },
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}

/* Coloured state dot + label (work-queue state pattern) */
export function StateDot({ tone = "live", label }: { tone?: "live" | "warn" | "err" | "dim"; label?: string }) {
  const map = {
    live: "bg-success pulse",
    warn: "bg-warning pulse",
    err:  "bg-danger pulse",
    dim:  "bg-fg-dim",
  } as const;
  return (
    <span className="inline-flex items-center gap-1.5">
      <span className={cn("size-1.5 rounded-full", map[tone])} />
      {label && <span>{label}</span>}
    </span>
  );
}
