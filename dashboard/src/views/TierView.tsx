import * as React from "react";
import { cn } from "@/lib/utils";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ARMS, type Snapshot, type TierId } from "@/lib/types";
import { TIER_COLOR, ARM_COLOR, ARM_LABEL, usd, cents, pct, tone, Stat, StatusChip, tierStatuses, Hint } from "@/components/lp2";
import { EquityCard, RecentExits, InventoryBars, armSeries } from "@/views/panels";

function ArmCard({ snap, t, a }: { snap: Snapshot; t: TierId; a: (typeof ARMS)[number] }) {
  const s = snap.tiers[t].arms[a];
  const prim = a === snap.primary;
  return (
    <Card className={cn("flex flex-col gap-3 p-4", prim && "ring-accent/30")}>
      <div className="flex items-center justify-between">
        <span className="flex items-center gap-2 text-[12px] font-semibold">
          <span className="size-2 rounded-full" style={{ background: ARM_COLOR[a] }} />
          {ARM_LABEL[a]} exit
        </span>
        {prim ? <Badge variant="accent">verdict arm</Badge> : <Badge variant="outline">reported</Badge>}
      </div>
      <div className="flex items-end justify-between">
        <span className={cn("num text-2xl font-semibold", tone(s.net))}>{usd(s.net)}</span>
        <span className={cn("num text-[14px] font-semibold", tone(s.exp_c))}>{cents(s.exp_c, 3)}<span className="text-[10px] font-normal text-fg-dim">/ct</span></span>
      </div>
      <div className="grid grid-cols-3 gap-3">
        <Stat label="gross" value={<span className={tone(s.gross)}>{usd(s.gross)}</span>} />
        <Stat label="taker fees" value={`$${s.fees.toFixed(2)}`} />
        <Stat label="W / L" value={`${s.wl[0]}/${s.wl[1]}`} sub={s.n ? `${pct(s.wl[0] / s.n, 0)} win` : undefined} />
        <Stat label="exits" value={s.n.toLocaleString()} sub={`${s.ct.toFixed(1)} ct`} />
        <Stat label="fills" value={s.fills.toLocaleString()} sub={`${s.ct_filled.toFixed(1)} ct`} />
        <Stat label="unresolved" value={<span className={s.unres ? "text-warning" : ""}>{s.unres}</span>} sub="no book ±30s" />
      </div>
    </Card>
  );
}

function CritDetail({ snap, t }: { snap: Snapshot; t: TierId }) {
  const ts = snap.tiers[t], c = ts.crit, th = snap.thr, st = tierStatuses(snap, t), g = snap.gate, o = snap.ops;
  const rows: [string, React.ReactNode, React.ReactNode, keyof typeof st][] = [
    ["P1 edge", <>{cents(c.p1.exp_c, 3)} · CI {c.p1.ci ? `[${c.p1.ci[0].toFixed(2)}, ${c.p1.ci[1].toFixed(2)}]` : "—"} · {c.p1.ct.toFixed(0)}ct · {c.p1.events} ev</>, <>CI lo &gt; {th.p1.exp_c}¢ · ≥{th.p1.ct.toLocaleString()}ct · ≥{th.p1.events} ev</>, "P1"],
    ["P3 days", <>{c.p3.pos}/{c.p3.days} positive{c.p3.frac != null ? ` (${pct(c.p3.frac, 0)})` : ""}</>, <>≥ {pct(th.p3, 0)}</>, "P3"],
    ["P4 drawdown", <>{usd(c.p4.maxdd)}</>, <>≤ ${ts.deposit}</>, "P4"],
    ["P5 ops", <>{snap.engine.restarts} restarts · {(o.gaps120_s / 60).toFixed(1)}m gaps</>, <>≤ 6 · ≤ 5m/wk</>, "P5"],
    ["P6 gate", <>ON {pct(g.on_window)} · spacing {g.med_spacing_s?.toFixed(2) ?? "—"}s</>, <>25–75% · ≤ {th.p6[2]}s</>, "P6"],
    ["P7 max-open", <>{c.p7.open_ct.toFixed(1)}ct open · {c.p7.trips} trips</>, <>&lt; {c.p7.limit}ct</>, "P7"],
  ];
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-1.5">
          Frozen criteria · {t}
          <Hint>Live progress only. CAPITAL-COMMIT-GRADE iff all six pass in the single frozen eval run at window close. P5/P6 are engine-wide.</Hint>
        </CardTitle>
        <CardDescription>value now vs frozen threshold</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col divide-y divide-line pt-0 text-[11px]">
        {rows.map(([k, v, thr, key]) => (
          <div key={k} className="flex items-center gap-3 py-2">
            <span className="w-24 shrink-0 font-medium">{k}</span>
            <span className="num min-w-0 flex-1 truncate text-foreground">{v}</span>
            <span className="num hidden shrink-0 text-fg-dim lg:inline">{thr}</span>
            <StatusChip s={st[key]} className="shrink-0" />
          </div>
        ))}
      </CardContent>
    </Card>
  );
}

function DaysCard({ snap, t }: { snap: Snapshot; t: TierId }) {
  const days = snap.tiers[t].days;
  const slots = Array.from({ length: 7 }, (_, i) => days.find((d) => d.day === i));
  const mx = Math.max(0.01, ...days.map((d) => Math.abs(d.net)));
  return (
    <Card>
      <CardHeader>
        <CardTitle>Window days · 30s net</CardTitle>
        <CardDescription>day buckets from window open (P3 basis)</CardDescription>
      </CardHeader>
      <CardContent className="grid grid-cols-7 gap-1.5 pt-1">
        {slots.map((d, i) => (
          <div key={i} className="flex flex-col items-center gap-1">
            <div className="relative flex h-16 w-full items-center rounded-md bg-raised ring-1 ring-line">
              <div className="absolute inset-x-0 top-1/2 h-px bg-line-2" />
              {d && (
                <div
                  className={cn("absolute inset-x-1.5 rounded-sm", d.net >= 0 ? "bg-success/70" : "bg-danger/70")}
                  style={d.net >= 0 ? { bottom: "50%", height: `${(d.net / mx) * 46}%` } : { top: "50%", height: `${(-d.net / mx) * 46}%` }}
                />
              )}
            </div>
            <span className="num text-[9px] text-fg-dim">D{i + 1}</span>
            <span className={cn("num text-[9.5px]", tone(d?.net))}>{d ? usd(d.net) : "·"}</span>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}

export function TierView({ snap, t }: { snap: Snapshot; t: TierId }) {
  const ts = snap.tiers[t];
  return (
    <div className="flex flex-col gap-3">
      <Card className="relative flex flex-wrap items-center gap-x-8 gap-y-3 overflow-hidden p-4">
        <span aria-hidden className="absolute inset-y-0 left-0 w-[3px]" style={{ background: TIER_COLOR[t] }} />
        <Stat label="deposit" value={`$${ts.deposit.toLocaleString()}`} sub="notional · zero money" />
        <Stat label="CAP_TOT / arm" value={`${ts.cap_tot} ct`} sub={`CONC_EV ${ts.conc_ev} ct`} />
        <Stat label="P7 hard stop" value={`${ts.crit.p7.limit} ct`} sub={`3× cap · ${ts.crit.p7.trips} trips`} />
        <Stat label="misses" value={ts.misses.toLocaleString()} sub="prints blocked by caps" />
        <div className="ml-auto flex flex-wrap gap-1.5">
          {Object.entries(tierStatuses(snap, t)).map(([k, v]) => (
            <span key={k} className="flex items-center gap-1 text-[10px] text-fg-muted">{k}<StatusChip s={v} /></span>
          ))}
        </div>
      </Card>
      <div className="grid gap-3 lg:grid-cols-3">
        {ARMS.map((a) => <ArmCard key={a} snap={snap} t={t} a={a} />)}
      </div>
      <div className="grid gap-3 xl:grid-cols-[1.35fr_1fr]">
        <EquityCard title={`${t} · cumulative net by exit horizon`} desc="$ after crossing + taker fee · stepped at each resolved exit" series={armSeries(snap, t)} />
        <CritDetail snap={snap} t={t} />
      </div>
      <div className="grid gap-3 xl:grid-cols-[1fr_1.35fr]">
        <div className="flex flex-col gap-3">
          <Card>
            <CardHeader>
              <CardTitle>Open inventory</CardTitle>
              <CardDescription>lots awaiting their crossing exit · vs CAP_TOT and the P7 stop · $ = committed (long p·q / short (1−p)·q)</CardDescription>
            </CardHeader>
            <CardContent className="pt-1"><InventoryBars snap={snap} t={t} /></CardContent>
          </Card>
          <DaysCard snap={snap} t={t} />
        </div>
        <RecentExits snap={snap} tier={t} />
      </div>
    </div>
  );
}
