import * as React from "react";
import { cn } from "@/lib/utils";
import { Card, CardHeader, CardTitle, CardDescription, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Table, THead, Th, Tr, TBody, Td } from "@/components/ui/table";
import { MultiLine, type Series } from "@/components/charts/multi-line";
import { TIERS, ARMS, type Snapshot, type TierId } from "@/lib/types";
import { TIER_COLOR, ARM_COLOR, ARM_LABEL, usd, cents, pct, tone, hhmm, Hint, StatusChip, tierStatuses, DotBar } from "@/components/lp2";

/* ---------- equity ---------- */
export function EquityCard({ title, desc, series, h = 220 }: { title: string; desc: string; series: Series[]; h?: number }) {
  return (
    <Card className="flex flex-col">
      <CardHeader className="flex-row items-start justify-between space-y-0">
        <div>
          <CardTitle>{title}</CardTitle>
          <CardDescription>{desc}</CardDescription>
        </div>
        <div className="flex flex-wrap justify-end gap-2 text-[10px] text-fg-muted">
          {series.map((s) => (
            <span key={s.key} className="flex items-center gap-1.5"><span className="size-2 rounded-full" style={{ background: s.color }} />{s.label}</span>
          ))}
        </div>
      </CardHeader>
      <CardContent className="pt-1">
        <MultiLine series={series} h={h} fmt={(v) => `${v < 0 ? "−" : ""}$${Math.abs(v).toFixed(2)}`} />
      </CardContent>
    </Card>
  );
}

/* ---------- arm comparison: tiers × exit horizons ---------- */
export function ArmMatrix({ snap, tiers = TIERS, onOpen }: { snap: Snapshot; tiers?: TierId[]; onOpen?: (t: TierId) => void }) {
  return (
    <Card>
      <CardHeader className="flex-row items-start justify-between space-y-0">
        <div>
          <CardTitle className="flex items-center gap-1.5">
            Exit-horizon arms
            <Hint>
              Every admitted lot is entered once per arm and flattened by CROSSING the recorded book at +30/60/120s (sell long at bid, cover short at ask), charged
              ceil(0.07·q·p·(1−p)) taker fee. Net = crossed exit − entry − fee. 30s is the frozen primary arm; 60s/120s are reported only.
            </Hint>
          </CardTitle>
          <CardDescription>net ¢/contract after crossing + taker fee · resolved exits only</CardDescription>
        </div>
        <Badge variant="accent">primary 30s</Badge>
      </CardHeader>
      <CardContent className="px-1.5 pb-2 pt-0">
        <Table>
          <THead>
            <Tr>
              <Th>tier</Th>
              {ARMS.map((a) => <Th key={a} className="text-right">{ARM_LABEL[a]} ¢/ct</Th>)}
              <Th className="text-right">30s net</Th>
              <Th className="text-right">30s fees</Th>
              <Th className="text-right">30s W/L</Th>
              <Th className="text-right">unres.</Th>
            </Tr>
          </THead>
          <TBody>
            {tiers.map((t) => {
              const A = snap.tiers[t].arms;
              const un = ARMS.reduce((s, a) => s + A[a].unres, 0);
              return (
                <Tr key={t} className={onOpen ? "cursor-pointer" : ""} onClick={() => onOpen?.(t)}>
                  <Td><span className="flex items-center gap-1.5 font-medium"><span className="size-2 rounded-full" style={{ background: TIER_COLOR[t] }} />{t}</span></Td>
                  {ARMS.map((a) => (
                    <Td key={a} className={cn("num text-right", tone(A[a].exp_c), a === "CROSS30" && "font-semibold")}>
                      {cents(A[a].exp_c, 3)}
                      <span className="ml-1 text-[9.5px] text-fg-dim">{A[a].ct.toFixed(0)}ct</span>
                    </Td>
                  ))}
                  <Td className={cn("num text-right", tone(A.CROSS30.net))}>{usd(A.CROSS30.net)}</Td>
                  <Td className="num text-right text-fg-muted">${A.CROSS30.fees.toFixed(2)}</Td>
                  <Td className="num text-right text-fg-muted">{A.CROSS30.wl[0]}/{A.CROSS30.wl[1]}</Td>
                  <Td className={cn("num text-right", un ? "text-warning" : "text-fg-dim")}>{un}</Td>
                </Tr>
              );
            })}
          </TBody>
        </Table>
      </CardContent>
    </Card>
  );
}

/* ---------- frozen criteria matrix (live telemetry) ---------- */
const CRIT_HELP: Record<string, string> = {
  P1: "Edge survives exit cost: 30s CROSS-net day×event-cluster bootstrap 95% CI lower > +0.35¢/ct, ≥ 8,000 ct, ≥ 20 events.",
  P3: "≥ 80% of UTC days-with-flow positive on 30s CROSS-net.",
  P4: "Max cumulative drawdown of 30s CROSS-net equity ≤ deposit.",
  P5: "Ops: ≥ 97% healthy cycles; ≤ 5 min/week of >120s book gaps; ≤ 6 restarts.",
  P6: "Gate liveness: OFF-rate within 25–75%; median decision spacing ≤ 1.5s.",
  P7: "Max-open-lots hard stop at 3× CAP_TOT never silently accumulates.",
};
export function CriteriaMatrix({ snap, tiers = TIERS }: { snap: Snapshot; tiers?: TierId[] }) {
  const keys = ["P1", "P3", "P4", "P5", "P6", "P7"] as const;
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-1.5">
          Frozen criteria · live progress
          <Hint>Telemetry only. The verdict is produced once by 08-prereg/prereg_eval_v2.py at window close; a tier is CAPITAL-COMMIT-GRADE iff P1∧P3∧P4∧P5∧P6∧P7.</Hint>
        </CardTitle>
        <CardDescription>per-tier status vs PREREGISTERED_two_window_A4 · verdict basis = 30s arm</CardDescription>
      </CardHeader>
      <CardContent className="px-1.5 pb-2 pt-0">
        <Table>
          <THead>
            <Tr>
              <Th>tier</Th>
              {keys.map((k) => (
                <Th key={k} className="text-center">
                  <span className="inline-flex items-center gap-1">{k}<Hint>{CRIT_HELP[k]}</Hint></span>
                </Th>
              ))}
            </Tr>
          </THead>
          <TBody>
            {tiers.map((t) => {
              const st = tierStatuses(snap, t);
              return (
                <Tr key={t}>
                  <Td><span className="flex items-center gap-1.5 font-medium"><span className="size-2 rounded-full" style={{ background: TIER_COLOR[t] }} />{t}</span></Td>
                  {keys.map((k) => <Td key={k} className="text-center"><StatusChip s={st[k]} /></Td>)}
                </Tr>
              );
            })}
          </TBody>
        </Table>
      </CardContent>
    </Card>
  );
}

/* ---------- gate + ops ---------- */
export function GateOpsCard({ snap }: { snap: Snapshot }) {
  const g = snap.gate, o = snap.ops, e = snap.engine;
  const onW = g.on_window;
  return (
    <Card>
      <CardHeader className="flex-row items-start justify-between space-y-0">
        <div>
          <CardTitle>Gate & engine health</CardTitle>
          <CardDescription>shared by all tiers · P5 / P6 / kill-switch</CardDescription>
        </div>
        <Badge variant={e.killed ? "warning" : "success"}>{e.killed ? "KILL-SWITCH ON" : "admitting"}</Badge>
      </CardHeader>
      <CardContent className="flex flex-col gap-3 pt-1 text-[11px]">
        <div>
          <div className="mb-1 flex justify-between text-fg-muted">
            <span>ON-rate · window</span>
            <span className="num font-semibold text-foreground">{pct(onW)}</span>
          </div>
          <div className="relative h-1.5 rounded-full bg-raised ring-1 ring-inset ring-line">
            <div className="absolute inset-y-0 rounded-full bg-success/25" style={{ left: "25%", width: "50%" }} />
            {onW != null && <div className="absolute top-1/2 size-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-foreground ring-2 ring-surface" style={{ left: `${onW * 100}%` }} />}
          </div>
          <div className="num mt-0.5 flex justify-between text-[9px] text-fg-dim"><span>0%</span><span>P6 band 25–75%</span><span>100%</span></div>
        </div>
        <div className="grid grid-cols-2 gap-x-4 gap-y-1.5 text-fg-muted">
          <span>decisions (window)</span><span className="num text-right text-foreground">{g.n_window.toLocaleString()}</span>
          <span>ON-rate 1h</span><span className="num text-right text-foreground">{pct(g.on_1h)}</span>
          <span>OFF chase / thin 1h</span><span className="num text-right text-foreground">{g.chase_1h} / {g.thin_1h}</span>
          <span>median dec. spacing</span><span className="num text-right text-foreground">{g.med_spacing_s == null ? "—" : `${g.med_spacing_s.toFixed(2)}s`}</span>
          <span>cycles · err</span><span className={cn("num text-right", e.err ? "text-warning" : "text-foreground")}>{e.cyc.toLocaleString()} · {e.err}</span>
          <span>restarts (≤6)</span><span className={cn("num text-right", e.restarts > 6 ? "text-danger" : "text-foreground")}>{e.restarts}</span>
          <span>book gaps &gt;120s</span><span className={cn("num text-right", o.gaps120_s > 300 ? "text-danger" : "text-foreground")}>{o.gaps120} · {(o.gaps120_s / 60).toFixed(1)}m</span>
          <span>engine heartbeat</span><span className={cn("num text-right", (e.hb_age ?? 999) > 600 ? "text-danger" : "text-foreground")}>{e.hb_age == null ? "—" : `${Math.round(e.hb_age)}s ago`}</span>
        </div>
      </CardContent>
    </Card>
  );
}

/* ---------- recent exits ---------- */
export function RecentExits({ snap, tier }: { snap: Snapshot; tier?: TierId }) {
  const rows = snap.recent.filter((r) => !tier || r.tier === tier).slice(0, 14);
  return (
    <Card>
      <CardHeader>
        <CardTitle>Recent crossed exits</CardTitle>
        <CardDescription>{tier ? `${tier} · ` : ""}entry @ print → flatten at book · fee charged · newest first</CardDescription>
      </CardHeader>
      <CardContent className="px-1.5 pb-2 pt-0">
        {rows.length === 0 ? (
          <div className="px-3 py-6 text-center text-[11px] text-fg-dim">no exits resolved yet</div>
        ) : (
          <Table>
            <THead>
              <Tr>
                <Th>exit Z</Th>{!tier && <Th>tier</Th>}<Th>arm</Th><Th>strike</Th><Th>side</Th>
                <Th className="text-right">entry→exit</Th><Th className="text-right">ct</Th><Th className="text-right">fee</Th><Th className="text-right">¢/ct</Th>
              </Tr>
            </THead>
            <TBody>
              {rows.map((r, i) => (
                <Tr key={i}>
                  <Td className="num text-fg-muted">{hhmm(r.t)}</Td>
                  {!tier && <Td><span className="num" style={{ color: TIER_COLOR[r.tier] }}>{r.tier}</span></Td>}
                  <Td className="num text-fg-muted">{ARM_LABEL[r.model]}</Td>
                  <Td className="num max-w-[170px]">{r.tk.replace("KXHIGH", "")}</Td>
                  <Td><Badge variant={r.side === "LONG" ? "info" : "default"} className="text-[9.5px]">{r.side}</Badge></Td>
                  <Td className="num text-right">{(r.ep * 100).toFixed(0)}→{(r.xp * 100).toFixed(0)}</Td>
                  <Td className="num text-right">{r.q.toFixed(2)}</Td>
                  <Td className="num text-right text-fg-muted">{(r.fee * 100).toFixed(1)}¢</Td>
                  <Td className={cn("num text-right font-semibold", tone(r.c_ct))}>{cents(r.c_ct, 1)}</Td>
                </Tr>
              ))}
            </TBody>
          </Table>
        )}
      </CardContent>
    </Card>
  );
}

/* ---------- markets ---------- */
export function MarketsCard({ snap }: { snap: Snapshot }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Watched books</CardTitle>
        <CardDescription>engine's current selection · prints/ON over the last hour</CardDescription>
      </CardHeader>
      <CardContent className="px-1.5 pb-2 pt-0">
        <Table>
          <THead>
            <Tr><Th>strike</Th><Th className="text-right">bid/ask</Th><Th className="text-right">spr</Th><Th className="text-right">Δmid 5m</Th><Th className="text-right">prints · ON</Th><Th className="text-right">age</Th></Tr>
          </THead>
          <TBody>
            {snap.markets.map((m) => (
              <Tr key={m.tk}>
                <Td className="num max-w-[170px]">{m.tk.replace("KXHIGH", "")}</Td>
                <Td className="num text-right">{(m.bb * 100).toFixed(0)}/{(m.ba * 100).toFixed(0)}</Td>
                <Td className={cn("num text-right", m.spread_c > 2.5 ? "text-warning" : "text-fg-muted")}>{m.spread_c.toFixed(0)}¢</Td>
                <Td className={cn("num text-right", tone(m.d_mid_5m))}>{m.d_mid_5m == null ? "—" : cents(m.d_mid_5m, 1)}</Td>
                <Td className="num text-right">{m.prints_1h}<span className="text-fg-dim"> · {m.on_1h}</span></Td>
                <Td className={cn("num text-right", m.age_s > 30 ? "text-danger" : "text-fg-dim")}>{m.age_s.toFixed(0)}s</Td>
              </Tr>
            ))}
          </TBody>
        </Table>
      </CardContent>
    </Card>
  );
}

/* ---------- activity ---------- */
export function ActivityCard({ snap }: { snap: Snapshot }) {
  const v = { DASH: "default", ENGINE: "info", P7: "danger", KILL: "warning", UNRES: "warning" } as const;
  return (
    <Card>
      <CardHeader>
        <CardTitle>Activity</CardTitle>
        <CardDescription>engine restarts · P7 trips · kill-switch · unresolved exits</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-2 pt-0 text-[11px]">
        {snap.activity.map((a, i) => (
          <div key={i} className="flex items-start gap-2">
            <span className="num w-14 shrink-0 pt-0.5 text-[10px] text-fg-dim">{hhmm(a.t).slice(0, 5)}Z</span>
            <Badge variant={v[a.kind]} className="shrink-0 text-[9.5px]">{a.kind}</Badge>
            <span className="text-fg-muted">{a.msg}</span>
          </div>
        ))}
        <div className="mt-1 rounded-md bg-raised px-2.5 py-2 font-mono text-[9.5px] leading-relaxed text-fg-dim ring-1 ring-line">
          {snap.engine.log.slice(-3).map((l, i) => <div key={i} className="truncate">{l}</div>)}
        </div>
      </CardContent>
    </Card>
  );
}

/* ---------- open inventory vs caps ---------- */
export function InventoryBars({ snap, t }: { snap: Snapshot; t: TierId }) {
  const ts = snap.tiers[t];
  const total = ARMS.reduce((s, a) => s + ts.open[a].ct, 0);
  return (
    <div className="flex flex-col gap-2">
      {ARMS.map((a) => (
        <div key={a} className="flex items-center gap-2 text-[10.5px]">
          <span className="num w-9 text-fg-muted">{ARM_LABEL[a]}</span>
          <DotBar value={ts.open[a].ct} max={ts.cap_tot} color={ARM_COLOR[a]} className="flex-1" />
          <span className="num w-24 text-right">{ts.open[a].ct.toFixed(1)}/{ts.cap_tot}ct</span>
          <span className="num w-14 text-right text-fg-dim">${ts.open[a].committed.toFixed(2)}</span>
        </div>
      ))}
      <div className="flex items-center gap-2 text-[10.5px]">
        <span className="num w-9 text-fg-dim">P7</span>
        <DotBar value={total} max={ts.crit.p7.limit} color="var(--color-danger)" className="flex-1" />
        <span className="num w-24 text-right text-fg-muted">{total.toFixed(1)}/{ts.crit.p7.limit}ct</span>
        <span className="num w-14 text-right text-fg-dim">{ts.crit.p7.trips} trips</span>
      </div>
    </div>
  );
}

export const tierSeries = (snap: Snapshot): Series[] =>
  TIERS.map((t) => ({ key: t, label: t, color: TIER_COLOR[t], points: snap.tiers[t].equity.CROSS30 }));
export const armSeries = (snap: Snapshot, t: TierId): Series[] =>
  ARMS.map((a) => ({ key: a, label: ARM_LABEL[a], color: ARM_COLOR[a], points: snap.tiers[t].equity[a] }));
