import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { TrendingUp, TrendingDown, Minus } from "lucide-react";

/* ReUI-pattern KPI tile (dashboards.md anatomy): tinted icon chip → eyebrow ·
   title → metric label → value at text-xl tabular → delta WITH baseline. */

export function KpiCard({
  icon,
  eyebrow,
  title,
  value,
  delta,
  baseline,
  sub,
  tone = "default",
}: {
  icon: React.ReactNode;
  eyebrow: string;
  title?: string;
  value: React.ReactNode;
  delta?: number | null;
  baseline?: string;
  sub?: React.ReactNode;
  tone?: "default" | "accent" | "success" | "warning" | "info";
}) {
  const toneCls = {
    default: "bg-raised ring-line",
    accent: "bg-accent-dim ring-accent/25",
    success: "bg-success-dim ring-success/25",
    warning: "bg-warning-dim ring-warning/25",
    info: "bg-info-dim ring-info/25",
  }[tone];

  return (
    <div
      data-slot="kpi-card"
      className="group relative flex flex-col gap-2 rounded-[var(--radius)] bg-surface p-3.5 ring-1 ring-line shadow-[inset_0_1px_0_rgba(255,255,255,0.03)]"
    >
      <div className="flex items-center justify-between gap-2">
        <span className={cn("inline-flex size-7 items-center justify-center rounded-md ring-1", toneCls)}>
          <span className="[&_svg]:size-3.5">{icon}</span>
        </span>
        <span className="text-[10px] font-medium uppercase tracking-wider text-fg-dim">{eyebrow}</span>
      </div>
      {title && (
        <Tooltip>
          <TooltipTrigger asChild><div className="w-fit cursor-help truncate max-w-full text-[11px] font-medium text-fg-muted">{title}</div></TooltipTrigger>
          <TooltipContent>{title}</TooltipContent>
        </Tooltip>
      )}
      <div className="flex items-baseline gap-2">
        <div className="text-xl font-semibold num leading-none heading">{value}</div>
        {delta != null && delta !== 0 && Math.abs(delta) > 1e-9 && (
          <DeltaChip value={delta} baseline={baseline} />
        )}
      </div>
      {(sub || baseline) && !sub ? null : null}
      {sub && <div className="text-[10.5px] text-fg-muted truncate">{sub}</div>}
    </div>
  );
}

export function DeltaChip({ value, baseline }: { value: number; baseline?: string }) {
  const dir = value > 0 ? "up" : value < 0 ? "down" : "flat";
  const Icon = dir === "up" ? TrendingUp : dir === "down" ? TrendingDown : Minus;
  const cls = dir === "up" ? "text-success" : dir === "down" ? "text-danger" : "text-fg-muted";
  return (
    <span className={cn("inline-flex items-baseline gap-0.5 rounded px-1 py-0.5 bg-raised ring-1 ring-line", cls)}>
      <Icon className="self-center !size-2.5" />
      <span className="num text-[10px] font-medium">{Math.abs(value) >= 1000 ? `${(Math.abs(value) / 1000).toFixed(1)}k` : Math.abs(value).toFixed(Math.abs(value) < 10 ? 1 : 0)}</span>
      {baseline && <span className="num text-fg-dim">({baseline})</span>}
    </span>
  );
}
