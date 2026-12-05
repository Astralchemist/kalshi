import * as React from "react";
import { cn } from "@/lib/utils";
import { StateDot } from "@/components/ui/badge";
import { TIERS, DEP, CAPS, ACCT_COLOR, ProofTimeline, totalPnl, isCapPinned } from "@/components/shared";
import type { Snapshot, TierId } from "@/lib/types";
import { Activity, LayoutGrid } from "lucide-react";

export type View = "OVERVIEW" | TierId;

const Section = ({ children }: { children: React.ReactNode }) => (
  <div className="px-2.5 pb-1 pt-3 text-[9px] font-semibold uppercase tracking-[0.14em] text-fg-dim">{children}</div>
);

function NavItem({
  active,
  onClick,
  children,
  accent,
}: {
  active: boolean;
  onClick: () => void;
  children: React.ReactNode;
  accent?: string;
}) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "group relative flex w-full flex-col gap-1.5 rounded-lg px-2.5 py-2 text-left transition-colors",
        active ? "bg-hover ring-1 ring-line-2" : "hover:bg-raised",
      )}
    >
      <span
        aria-hidden
        className={cn("absolute inset-y-2 left-0 w-[3px] rounded-r-full transition-opacity", active ? "opacity-100" : "opacity-0")}
        style={{ background: accent ?? "var(--color-accent)" }}
      />
      {children}
    </button>
  );
}

export function Sidebar({
  snap,
  age,
  view,
  setView,
}: {
  snap: Snapshot | null;
  age: number;
  view: View;
  setView: (v: View) => void;
}) {
  const live = age <= 15;
  return (
    <aside className="fixed inset-y-2 left-2 z-50 hidden w-60 flex-col overflow-hidden rounded-2xl bg-surface shadow-[0_8px_30px_rgb(0_0_0/0.35)] ring-1 ring-line md:flex">
      {/* brand */}
      <div className="flex items-center gap-2.5 border-b border-line px-3.5 py-3.5">
        <span className="grid size-8 place-items-center rounded-xl bg-accent-dim ring-1 ring-accent/30">
          <Activity className="size-4 text-accent" />
        </span>
        <div className="min-w-0">
          <div className="text-[13px] font-semibold heading leading-tight">LP1 Paper Desk</div>
          <div className="text-[9.5px] text-fg-dim">weather markets · zero real money</div>
        </div>
      </div>

      <div className="flex min-h-0 flex-1 flex-col overflow-y-auto px-2 pb-2">
        <Section>Desk</Section>
        <NavItem active={view === "OVERVIEW"} onClick={() => setView("OVERVIEW")}>
          <span className="flex items-center gap-2">
            <LayoutGrid className="size-3.5 text-fg-muted" />
            <span className="flex-1 text-[12px] font-medium">Overview</span>
            {snap && (
              <span className={cn("num text-[10px]", TIERS.reduce((a, t) => a + totalPnl(snap.tiers[t]), 0) >= 0 ? "text-success" : "text-danger")}>
                {(() => {
                  const v = TIERS.reduce((a, t) => a + totalPnl(snap.tiers[t]), 0);
                  return `${v >= 0 ? "+" : "−"}$${Math.abs(v).toFixed(2)}`;
                })()}
              </span>
            )}
          </span>
        </NavItem>

        <Section>Accounts</Section>
        <div className="flex flex-col gap-0.5">
          {TIERS.map((t) => {
            const tr = snap?.tiers?.[t];
            const committed = tr?.anatomy?.committed ?? 0;
            const util = (100 * committed) / DEP[t];
            const tot = tr ? totalPnl(tr) : 0;
            const today = tr ? (tr.day_ct?.SWEEP ?? 0) + (tr.day_ct?.PROPT ?? 0) : 0;
            const pinned = tr ? isCapPinned(tr, t) : false;
            return (
              <NavItem key={t} active={view === t} onClick={() => setView(t)} accent={ACCT_COLOR[t]}>
                <span className="flex items-center gap-2">
                  <span className="size-2.5 shrink-0 rounded-full ring-2 ring-surface" style={{ background: ACCT_COLOR[t] }} />
                  <span className="flex-1 text-[12px] font-medium">
                    {t}
                    <span className="num pl-1.5 text-[9.5px] font-normal text-fg-dim">${DEP[t].toLocaleString()}</span>
                  </span>
                  <span
                    className={cn(
                      "num rounded-md px-1.5 py-0.5 text-[9.5px] ring-1",
                      tot > 0 ? "bg-success-dim text-success ring-success/20"
                        : tot < 0 ? "bg-danger-dim text-danger ring-danger/20"
                        : "bg-raised text-fg-dim ring-line",
                    )}
                  >
                    {tot >= 0 ? "+" : "−"}${Math.abs(tot).toFixed(2)}
                  </span>
                </span>
                <span className="relative h-1 w-full overflow-hidden rounded-full bg-raised">
                  <span
                    className="absolute inset-y-0 left-0 rounded-full"
                    style={{ width: `${Math.min(100, util)}%`, background: ACCT_COLOR[t], transition: "width .6s cubic-bezier(.16,1,.3,1)" }}
                  />
                </span>
                <span className="num flex justify-between text-[9.5px] text-fg-dim">
                  <span>${committed.toFixed(0)} · {util.toFixed(1)}%</span>
                  <span className={pinned ? "text-warning" : ""}>
                    {pinned ? "CAP-PINNED" : `${today.toFixed(0)}ct today / ${CAPS[t]}cap`}
                  </span>
                </span>
              </NavItem>
            );
          })}
        </div>

        <Section>Proof timeline</Section>
        <div className="mx-0.5 rounded-xl bg-raised/60 p-3 ring-1 ring-line">
          {snap ? <ProofTimeline now={snap.t} /> : <div className="h-24 skel rounded-md" />}
        </div>
      </div>

      {/* engine footer */}
      <div className="border-t border-line bg-raised/40 px-3.5 py-3">
        <div className="flex items-center justify-between">
          <span className="inline-flex items-center gap-1.5 text-[10.5px] text-fg-muted">
            <StateDot tone={live ? "live" : "err"} />
            engine {live ? "live" : "stale"}
          </span>
          <span className="num text-[9.5px] text-fg-dim">{live ? `${age}s` : `${age}s ago`}</span>
        </div>
        <div className="num mt-1.5 grid grid-cols-2 gap-x-2 gap-y-0.5 text-[9.5px] text-fg-dim">
          <span>books/s <b className="text-foreground">{snap?.books_ps.toFixed(1) ?? "—"}</b></span>
          <span>prints/m <b className="text-foreground">{snap?.trades_pm.toFixed(1) ?? "—"}</b></span>
          <span>cyc <b className="text-foreground">{snap?.cyc.toLocaleString() ?? "—"}</b></span>
          <span>err <b className={cn(snap?.err ? "text-danger" : "text-foreground")}>{snap?.err ?? "—"}</b></span>
        </div>
      </div>
    </aside>
  );
}
