import { cn } from "@/lib/utils";
import { Card } from "@/components/ui/card";
import { NumberTicker } from "@/components/kokonutui/number-ticker";
import { TIERS, type Snapshot, type TierId } from "@/lib/types";
import { TIER_COLOR, cents, tone, DotBar, tierStatuses } from "@/components/lp2";
import { EquityCard, ArmMatrix, CriteriaMatrix, GateOpsCard, RecentExits, MarketsCard, ActivityCard, InventoryBars, tierSeries } from "@/views/panels";
import { ArrowUpRight } from "lucide-react";

function TierCard({ snap, t, onOpen }: { snap: Snapshot; t: TierId; onOpen: () => void }) {
  const ts = snap.tiers[t], a = ts.arms.CROSS30, c = ts.crit, th = snap.thr.p1;
  const st = tierStatuses(snap, t);
  return (
    <Card className="group relative flex cursor-pointer flex-col gap-3 overflow-hidden p-4 transition-colors hover:ring-line-2" onClick={onOpen}>
      <span aria-hidden className="absolute inset-x-0 top-0 h-[2px]" style={{ background: TIER_COLOR[t] }} />
      <div className="flex items-center justify-between">
        <span className="flex items-center gap-2 text-[12px] font-semibold">
          <span className="size-2 rounded-full" style={{ background: TIER_COLOR[t] }} />
          {t}
          <span className="num text-[10.5px] font-normal text-fg-dim">${ts.deposit} · cap {ts.cap_tot} · ev {ts.conc_ev}</span>
        </span>
        <ArrowUpRight className="size-3.5 text-fg-dim transition-colors group-hover:text-foreground" />
      </div>
      <div className="flex items-end justify-between gap-2">
        <div>
          <div className="text-[9.5px] uppercase tracking-wider text-fg-dim">30s CROSS-net</div>
          <NumberTicker value={Math.abs(a.net)} prefix={a.net < 0 ? "−$" : "+$"} precision={2} className={cn("text-2xl font-semibold", tone(a.net))} />
        </div>
        <div className="text-right">
          <div className={cn("num text-[15px] font-semibold", tone(a.exp_c))}>{cents(a.exp_c, 3)}</div>
          <div className="text-[9.5px] text-fg-dim">per contract · net</div>
        </div>
      </div>
      <div className="flex flex-col gap-1">
        <div className="flex justify-between text-[10px] text-fg-muted">
          <span>P1 sample</span>
          <span className="num">{a.ct.toFixed(0)}/{th.ct.toLocaleString()}ct · {c.p1.events}/{th.events} ev</span>
        </div>
        <DotBar value={a.ct} max={th.ct} color={TIER_COLOR[t]} />
        <div className="flex justify-between text-[10px] text-fg-dim">
          <span>boot 95% CI</span>
          <span className="num">{c.p1.ci ? `[${c.p1.ci[0].toFixed(2)}, ${c.p1.ci[1].toFixed(2)}]¢ · need lo > ${th.exp_c}` : "needs ≥5 day×event clusters"}</span>
        </div>
      </div>
      <div className="flex items-center justify-between rounded-md bg-raised px-2.5 py-1.5 text-[10.5px] ring-1 ring-line">
        <span className="text-fg-muted">at risk now · 30s arm</span>
        <span className="num"><span className="font-semibold text-warning">${ts.risk.now.toFixed(2)}</span><span className="text-fg-dim"> · {(ts.risk.pct * 100).toFixed(2)}% of dep · {ts.risk.lots} lots</span></span>
      </div>
      <InventoryBars snap={snap} t={t} />
      <div className="flex gap-1">
        {Object.entries(st).map(([k, v]) => (
          <span
            key={k}
            className={cn(
              "num flex-1 rounded py-0.5 text-center text-[9px] ring-1",
              v === "PASS" || v === "ON-TRACK" ? "bg-success-dim text-success ring-success/20"
                : v === "ACCRUING" ? "bg-raised text-fg-dim ring-line"
                : v === "AT-RISK" ? "bg-warning-dim text-warning ring-warning/20" : "bg-danger-dim text-danger ring-danger/20",
            )}
            title={v}
          >
            {k}
          </span>
        ))}
      </div>
    </Card>
  );
}

export function Overview({ snap, open }: { snap: Snapshot; open: (t: TierId) => void }) {
  return (
    <div className="flex flex-col gap-3">
      <div className="grid gap-3 sm:grid-cols-2 2xl:grid-cols-4">
        {TIERS.map((t) => <TierCard key={t} snap={snap} t={t} onOpen={() => open(t)} />)}
      </div>
      <div className="grid gap-3 xl:grid-cols-[1.35fr_1fr]">
        <EquityCard title="Cumulative 30s CROSS-net" desc="per tier · $ after crossing + taker fee · stepped at each resolved exit" series={tierSeries(snap)} />
        <ArmMatrix snap={snap} onOpen={open} />
      </div>
      <div className="grid gap-3 xl:grid-cols-[1.35fr_1fr]">
        <CriteriaMatrix snap={snap} />
        <GateOpsCard snap={snap} />
      </div>
      <div className="grid gap-3 xl:grid-cols-2">
        <RecentExits snap={snap} />
        <MarketsCard snap={snap} />
      </div>
      <ActivityCard snap={snap} />
    </div>
  );
}
