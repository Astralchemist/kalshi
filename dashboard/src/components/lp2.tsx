import * as React from "react";
import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Tooltip, TooltipTrigger, TooltipContent } from "@/components/ui/tooltip";
import type { Snapshot, TierId, Arm } from "@/lib/types";
import { Info } from "lucide-react";

export const TIER_COLOR: Record<TierId, string> = {
  T100: "var(--color-t100)",
  T600: "var(--color-t600)",
  T1000: "var(--color-t1000)",
  T2500: "var(--color-t2500)",
};
export const ARM_COLOR: Record<Arm, string> = {
  CROSS30: "var(--color-accent)",
  CROSS60: "var(--color-info)",
  CROSS120: "rgba(255,255,255,0.55)",
};
export const ARM_LABEL: Record<Arm, string> = { CROSS30: "30s", CROSS60: "60s", CROSS120: "120s" };

export const usd = (v: number | null | undefined, d = 2) =>
  v == null || Number.isNaN(v) ? "—" : `${v >= 0 ? "+" : "−"}$${Math.abs(v).toFixed(d)}`;
export const cents = (v: number | null | undefined, d = 2) =>
  v == null || Number.isNaN(v) ? "—" : `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(d)}¢`;
export const pct = (v: number | null | undefined, d = 1) => (v == null ? "—" : `${(v * 100).toFixed(d)}%`);
export const tone = (v: number | null | undefined) =>
  v == null ? "text-fg-muted" : v > 0 ? "text-success" : v < 0 ? "text-danger" : "text-fg-muted";
export const hhmm = (t: number) => new Date(t * 1000).toISOString().slice(11, 19);
export const dayLabel = (t: number) =>
  new Date(t * 1000).toLocaleString("en-US", { month: "short", day: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false, timeZone: "UTC" }) + "Z";

/** window clock: day N of 7, fraction elapsed */
export function windowClock(s: Snapshot) {
  const span = s.win_to - s.win_from;
  const el = Math.max(0, Math.min(span, s.t - s.win_from));
  return { frac: el / span, day: Math.min(7, Math.floor(el / 86400) + 1), leftH: Math.max(0, (s.win_to - s.t) / 3600) };
}

export type Status = "PASS" | "ON-TRACK" | "ACCRUING" | "AT-RISK" | "FAIL";
export function StatusChip({ s, className }: { s: Status; className?: string }) {
  const v = { PASS: "success", "ON-TRACK": "success", ACCRUING: "default", "AT-RISK": "warning", FAIL: "danger" } as const;
  return <Badge variant={v[s]} className={cn("num text-[10px]", className)}>{s}</Badge>;
}

export function Hint({ children }: { children: React.ReactNode }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <button className="inline-flex text-fg-dim hover:text-fg-muted" aria-label="details">
          <Info className="size-3" />
        </button>
      </TooltipTrigger>
      <TooltipContent className="max-w-[320px] text-[11px] leading-snug">{children}</TooltipContent>
    </Tooltip>
  );
}

export function Stat({ label, value, sub, className }: { label: React.ReactNode; value: React.ReactNode; sub?: React.ReactNode; className?: string }) {
  return (
    <div className={cn("flex min-w-0 flex-col gap-0.5", className)}>
      <span className="text-[9.5px] font-medium uppercase tracking-wider text-fg-dim">{label}</span>
      <span className="num truncate text-[15px] font-semibold">{value}</span>
      {sub && <span className="truncate text-[10.5px] text-fg-muted">{sub}</span>}
    </div>
  );
}

/** Live criterion statuses for one tier — TELEMETRY; verdict is the frozen eval at window close. */
export function tierStatuses(s: Snapshot, t: TierId) {
  const c = s.tiers[t].crit, th = s.thr, closed = s.t >= s.win_to;
  const enough = c.p1.ct >= th.p1.ct && c.p1.events >= th.p1.events;
  const lo = c.p1.ci?.[0];
  const p1: Status = enough
    ? (c.p1.ok_text ? "PASS" : closed ? "FAIL" : "AT-RISK")
    : lo != null && lo > th.p1.exp_c ? "ON-TRACK"
    : (c.p1.exp_c ?? 0) < 0 && c.p1.ct > 500 ? "AT-RISK" : "ACCRUING";
  const p3: Status = c.p3.days < 2 ? "ACCRUING" : c.p3.ok ? "ON-TRACK" : (c.p3.frac ?? 0) < th.p3 ? "AT-RISK" : "ON-TRACK";
  const p4: Status = c.p4.ok ? (-c.p4.maxdd > 0.5 * s.tiers[t].deposit ? "AT-RISK" : "ON-TRACK") : "FAIL";
  const p5: Status = s.ops.p5_ok ? "ON-TRACK" : "AT-RISK";
  const p6: Status = s.gate.n_window < 200 ? "ACCRUING" : s.gate.p6_ok ? "ON-TRACK" : "AT-RISK";
  const p7: Status = c.p7.trips > 0 ? "AT-RISK" : "ON-TRACK";
  const fin = (x: Status): Status => (closed ? (x === "ON-TRACK" || x === "PASS" ? "PASS" : "FAIL") : x);
  return { P1: fin(p1), P3: fin(p3), P4: fin(p4), P5: fin(p5), P6: fin(p6), P7: fin(p7) };
}

export function DotBar({ value, max, color, className }: { value: number; max: number; color: string; className?: string }) {
  const f = max > 0 ? Math.min(1, value / max) : 0;
  return (
    <div className={cn("relative h-1.5 overflow-hidden rounded-full bg-raised ring-1 ring-inset ring-line", className)}>
      <div className="absolute inset-y-0 left-0 rounded-full transition-[width] duration-700" style={{ width: `${f * 100}%`, background: color }} />
    </div>
  );
}
