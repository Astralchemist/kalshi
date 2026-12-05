import * as React from "react";
import { cn } from "@/lib/utils";
import { StateDot } from "@/components/ui/badge";
import { TIERS, type Snapshot, type TierId } from "@/lib/types";
import { TIER_COLOR, usd, cents, tone, windowClock, tierStatuses } from "@/components/lp2";
import { Zap, LayoutGrid } from "lucide-react";

export type View = "OVERVIEW" | TierId;

const Section = ({ children }: { children: React.ReactNode }) => (
  <div className="px-2.5 pb-1 pt-3 text-[9px] font-semibold uppercase tracking-[0.14em] text-fg-dim">{children}</div>
);

function NavItem({ active, onClick, children, accent }: { active: boolean; onClick: () => void; children: React.ReactNode; accent?: string }) {
  return (
    <button
      onClick={onClick}
      className={cn("group relative flex w-full flex-col gap-1.5 rounded-lg px-2.5 py-2 text-left transition-colors", active ? "bg-hover ring-1 ring-line-2" : "hover:bg-raised")}
    >
      <span aria-hidden className={cn("absolute inset-y-2 left-0 w-[3px] rounded-r-full transition-opacity", active ? "opacity-100" : "opacity-0")} style={{ background: accent ?? "var(--color-accent)" }} />
      {children}
    </button>
  );
}

export function Sidebar({ snap, age, view, setView }: { snap: Snapshot | null; age: number; view: View; setView: (v: View) => void }) {
  const live = age <= 15;
  const tot = snap ? TIERS.reduce((a, t) => a + snap.tiers[t].arms.CROSS30.net, 0) : null;
  const wc = snap ? windowClock(snap) : null;
  return (
    <aside className="fixed inset-y-2 left-2 z-50 hidden w-60 flex-col overflow-hidden rounded-2xl bg-surface shadow-[0_8px_30px_rgb(0_0_0/0.35)] ring-1 ring-line md:flex">
      <div className="flex items-center gap-2.5 border-b border-line px-3.5 py-3.5">
        <span className="grid size-8 place-items-center rounded-xl bg-accent-dim ring-1 ring-accent/30">
          <Zap className="size-4 text-accent" />
        </span>
        <div className="min-w-0">
          <div className="text-[13px] font-semibold heading leading-tight">{snap?.study ?? "LP3"} Desk</div>
          <div className="text-[9.5px] text-fg-dim">{snap?.mode ?? "wedge"} · zero real money</div>
        </div>
      </div>

      <div className="flex min-h-0 flex-1 flex-col overflow-y-auto px-2 pb-2">
        <Section>Desk</Section>
        <NavItem active={view === "OVERVIEW"} onClick={() => setView("OVERVIEW")}>
          <span className="flex items-center gap-2">
            <LayoutGrid className="size-3.5 text-fg-muted" />
            <span className="flex-1 text-[12px] font-medium">Overview</span>
            <span className={cn("num text-[10px]", tone(tot))}>{usd(tot)}</span>
          </span>
          <span className="text-[9.5px] text-fg-dim">all tiers · 30s arm net of fees</span>
        </NavItem>

        <Section>Accounts</Section>
        {TIERS.map((t) => {
          const ts = snap?.tiers[t];
          const a = ts?.arms.CROSS30;
          const st = snap ? tierStatuses(snap, t) : null;
          const bad = st ? Object.values(st).filter((x) => x === "AT-RISK" || x === "FAIL").length : 0;
          return (
            <NavItem key={t} active={view === t} onClick={() => setView(t)} accent={TIER_COLOR[t]}>
              <span className="flex items-center gap-2">
                <span className="size-2 rounded-full" style={{ background: TIER_COLOR[t] }} />
                <span className="flex-1 text-[12px] font-medium">{t}</span>
                <span className={cn("num text-[10px]", tone(a?.net))}>{usd(a?.net)}</span>
              </span>
              <span className="flex items-center justify-between text-[9.5px] text-fg-dim">
                <span className="num">${ts?.deposit ?? "—"} · cap {ts?.cap_tot ?? "—"}ct</span>
                <span className={cn("num", tone(a?.exp_c))}>{cents(a?.exp_c)}/ct</span>
              </span>
              {st && (
                <span className="flex gap-0.5">
                  {Object.entries(st).map(([k, v]) => (
                    <span
                      key={k}
                      title={`${k}: ${v}`}
                      className={cn(
                        "h-1 flex-1 rounded-full",
                        v === "PASS" || v === "ON-TRACK" ? "bg-success/60" : v === "ACCRUING" ? "bg-white/15" : v === "AT-RISK" ? "bg-warning/70" : "bg-danger/70",
                      )}
                    />
                  ))}
                </span>
              )}
              {bad > 0 && <span className="text-[9px] text-warning">{bad} criterion{bad > 1 ? "a" : ""} at risk</span>}
            </NavItem>
          );
        })}
      </div>

      <div className="flex flex-col gap-2 border-t border-line px-3.5 py-3 text-[10px] text-fg-muted">
        {wc && (
          <div className="flex flex-col gap-1">
            <div className="flex justify-between">
              <span>window A · day <span className="num">{wc.day}</span>/7</span>
              <span className="num">{wc.leftH.toFixed(0)}h left</span>
            </div>
            <div className="h-1 rounded-full bg-raised">
              <div className="h-full rounded-full bg-accent/70" style={{ width: `${wc.frac * 100}%` }} />
            </div>
          </div>
        )}
        <div className="flex items-center justify-between">
          <StateDot tone={!live ? "err" : snap?.engine.killed ? "warn" : "live"} label={!live ? "snapshot stale" : snap?.engine.killed ? "kill-switch on" : "engine live"} />
          <span className="num">{age}s</span>
        </div>
      </div>
    </aside>
  );
}
