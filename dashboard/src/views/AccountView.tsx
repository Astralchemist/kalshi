import * as React from "react";
import { cn } from "@/lib/utils";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/card";
import { Badge, StateDot } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Table, THead, Th, Tr, TBody, Td } from "@/components/ui/table";
import { Tooltip, TooltipTrigger, TooltipContent } from "@/components/ui/tooltip";
import { NumberTicker } from "@/components/kokonutui/number-ticker";
import { MiniArea } from "@/components/charts/mini-area";
import { KpiCard } from "@/components/reui/kpi-card";
import { MultiLine } from "@/components/charts/multi-line";
import { AnimatedSegmented } from "@/components/kokonutui/animated-segmented";
import {
  BandRow,
  LadderChips,
  TIERS,
  DEP,
  CAPS,
  CONC,
  InfoHint,
  StatusChip,
  sliceRing,
  LotsTable,
  ActivityFeed,
  isCapPinned,
  fillAdmit,
  NextUp,
  LedgerDay,
  ACCT_COLOR,
  AcctDot,
  totalPnl,
  type ProofStatus,
  type Win,
} from "@/components/shared";
import type { Snapshot, TierId, CritState } from "@/lib/types";
import { ArrowUpRight, Gauge, Layers, Layers3, LineChart, Lock, Radio, ShieldCheck, TrendingUp, Wallet, Wrench } from "lucide-react";

const P1_DEF =
  "PROPT-band fills pooled DEC01 00:00 → DEC26 23:59 UTC: day-cluster bootstrap lower bound of realized SETTLE cents/contract > +0.35¢ AND ≥8,000 contracts AND ≥20 events.";
const P2_DEF =
  "SWEEP (optimistic) − PROPT (conservative) band gap reported; the VERDICT always rests on PROPT — passing SWEEP alone proves nothing.";
const P3_DEF = "≥80% of UTC days with any PROPT settles show positive day-sum; worst XMASWK-day is reported but cannot veto.";
const P4_DEF = "Running peak-to-trough drawdown of in-window realized equity must stay above −(deposit)$ at every moment.";
const P6_DEF = "Global gate-liveness guard: ON-rate within [25%,75%] across all prints (engine-wide).";

/** Derive a live on-track status WITHOUT claiming any verdict (eval script only). */
function statusOf(crit: CritState | undefined, which: "P1" | "P2" | "P3"): ProofStatus {
  if (!crit) return "TOO-EARLY";
  if (!crit.in_window) return "TOO-EARLY";
  const pr = crit.propt;
  if (which === "P1") {
    if (pr.ct < crit.p1_thr.ct * 0.05) return "TOO-EARLY"; // <5% of sample
    if (pr.exp_c == null) return "TOO-EARLY";
    return pr.exp_c >= crit.p1_thr.exp_c ? "ON-TRACK" : "AT-RISK";
  }
  if (which === "P2") {
    // report-only: "on track" once both bands have a measurable realized expectancy
    const sw = crit.sweep;
    if (pr.exp_c == null || sw.exp_c == null || pr.ct < crit.p1_thr.ct * 0.05) return "TOO-EARLY";
    return "ON-TRACK";
  }
  if (which === "P3") {
    if (crit.days_tot < 3) return "TOO-EARLY";
    const rate = crit.days_pos / Math.max(1, crit.days_tot);
    return rate >= 0.8 ? "ON-TRACK" : rate >= 0.6 ? "AT-RISK" : "WOULD-FAIL";
  }
  return "TOO-EARLY";
}

function DayDots({ days }: { days: Record<string, number> }) {
  const entries = Object.entries(days).sort(([a], [b]) => (a < b ? -1 : 1)).slice(-16);
  return (
    <div className="flex items-center gap-[3px]">
      {entries.length === 0 && <span className="text-[9.5px] text-fg-dim">no settled days yet</span>}
      {entries.map(([d, v]) => (
        <Tooltip key={d}>
          <TooltipTrigger asChild>
            <span
              className={cn(
                "size-2.5 rounded-[2px] ring-1",
                v > 0 ? "bg-success ring-success/30"
                  : v < 0 ? "bg-danger ring-danger/30"
                  : "bg-raised ring-line",
              )}
            />
          </TooltipTrigger>
          <TooltipContent>{d}: ${v.toFixed(2)} settle-basis</TooltipContent>
        </Tooltip>
      ))}
    </div>
  );
}

function ProofRow({
  tag,
  def,
  status,
  main,
  right,
}: {
  tag: string;
  def: string;
  status: ProofStatus;
  main: React.ReactNode;
  right?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col gap-1 border-b border-line py-2 last:border-0 last:pb-0">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <span className="rounded bg-raised px-1 py-px text-[9px] font-bold tracking-widest text-fg-muted ring-1 ring-line">{tag}</span>
          <Tooltip>
            <TooltipTrigger asChild><InfoHint /></TooltipTrigger>
            <TooltipContent>{def}</TooltipContent>
          </Tooltip>
        </div>
        <StatusChip status={status} />
      </div>
      <div className="flex flex-wrap items-center justify-between gap-x-3">{main}</div>
      {right}
    </div>
  );
}

export function AccountView({ snap, tier }: { snap: Snapshot | null; tier: TierId }) {
  if (!snap) return <div className="grid h-64 place-items-center skel rounded-[var(--radius)] ring-1 ring-line" />;
  const tr = snap.tiers[tier];
  const an = tr.anatomy;
  const crit = tr.crit;
  const dep = DEP[tier];
  const p4status: ProofStatus = !crit?.in_window
    ? "TOO-EARLY"
    : -crit.maxdd <= dep
      ? (-crit.maxdd > 0.7 * dep ? "AT-RISK" : "ON-TRACK")
      : "WOULD-FAIL";
  const onRate = snap.on_rate_1h;
  const p6status: ProofStatus = !(onRate > 0.25 && onRate < 0.75) ? (onRate === 0 ? "TOO-EARLY" : "WOULD-FAIL") : "ON-TRACK";

  const freePct = (100 * an.free) / dep;
  const lonPct = (100 * an.long_cash) / dep;
  const shorPct = (100 * an.short_margin) / dep;

  const myPositions = snap.positions
    .filter((p) => (p.q_all?.[tier] ?? p.q[tier]) > 0)
    .sort((a, b) => (b.lock_t?.[tier] ?? 0) - (a.lock_t?.[tier] ?? 0));
  const myLots = snap.lots_t?.[tier] ?? [];
  const fillRatio = fillAdmit(tr);
  const pinned = isCapPinned(tr, tier);
  const capQ = CAPS[tier] * 2;

  return (
    <>
      {/* header card */}
      <Card className="dotgrid">
        <CardContent className="pt-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <span className="grid size-9 place-items-center rounded-lg bg-accent-dim ring-1 ring-accent/30">
                <Layers3 className="size-5 text-accent" />
              </span>
              <div>
                <div className="flex items-baseline gap-2">
                  <span className="text-lg font-bold heading leading-none">{tier}</span>
                  <Badge variant="outline" className="num px-1.5 py-0">${dep}</Badge>
                  {pinned ? <Badge variant="warning" className="px-1.5 py-0">CAP-PINNED</Badge>
                    : <Badge variant="success" className="px-1.5 py-0">RUNNING</Badge>}
                </div>
                <div className="num pt-0.5 text-[10px] text-fg-dim">
                  caps {CAPS[tier]}ct ×2 bands · conc {CONC[tier]}/event · window {crit?.window ?? "DEC01–26"}
                </div>
              </div>
            </div>
            <div className="flex items-center gap-2"><LadderChips rungs={snap.ladder?.[tier]} /></div>
            <div className="ml-auto flex items-baseline gap-3 rounded-lg bg-raised/70 px-3 py-1.5 ring-1 ring-line">
              <NumberTicker value={an.committed} prefix="$" precision={2} className="text-xl font-bold" />
              <span className="text-[10px] text-fg-dim num leading-tight">
                committed<br />of ${dep}
              </span>
              <span className={cn("num text-sm font-semibold", tr.realized_settle >= 0 ? "text-success" : "text-danger")}>
                real <NumberTicker value={tr.realized_settle} prefix="$" plus precision={2} className="inherit" />
              </span>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* account KPIs — this account only */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          icon={<Wallet />}
          eyebrow="Committed"
          title={`Exact committed capital of this $${dep.toLocaleString()} account (long cash + short margin, both bands)`}
          value={<NumberTicker value={an.committed} prefix="$" precision={2} />}
          sub={<span className="num">{((100 * an.committed) / dep).toFixed(1)}% of deposit · free ${an.free.toFixed(2)}</span>}
          tone="accent"
        />
        <KpiCard
          icon={<Layers />}
          eyebrow="Open contracts"
          title={`Open ct across SWEEP + PROPT books; cap ${CAPS[tier]}ct per book`}
          value={<><NumberTicker value={tr.open} precision={0} /> <span className="text-xs text-fg-dim">/ {capQ} ct</span></>}
          sub={
            <span className="flex items-center gap-2">
              <Progress value={(tr.open / capQ) * 100} tone={pinned ? "warn" : "neutral"} instant className="h-1 w-16" />
              <span className="num">SW {tr.ledgers.SWEEP.q_open.toFixed(0)} · PT {tr.ledgers.PROPT.q_open.toFixed(0)}</span>
            </span>
          }
          tone="info"
        />
        <KpiCard
          icon={<ArrowUpRight />}
          eyebrow="Settled P&L"
          title="Settle-realized $ for this account (next-morning settled results; lags ~1 day)"
          value={<NumberTicker value={tr.realized_settle} prefix="$" precision={2} plus />}
          sub={<span className="num">W/L {tr.wl[0]}/{tr.wl[1]} · {(100 * tr.realized_settle / dep).toFixed(2)}% on deposit</span>}
          tone={tr.realized_settle >= 0 ? "success" : "warning"}
        />
        <KpiCard
          icon={<Gauge />}
          eyebrow="Fill admission"
          title="Share of attempted fills this account admitted (rest missed on caps / ceilings)"
          value={<NumberTicker value={fillRatio * 100} suffix="%" precision={1} />}
          sub={<span className="num">fills {tr.fills_tot.toLocaleString()} · miss {tr.misses.toLocaleString()}</span>}
          tone={fillRatio > 0.5 ? "default" : "warning"}
        />
      </div>

      <div className="grid grid-cols-1 gap-3 xl:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
      <div className="flex flex-col gap-3">
      {/* THE PROOF GRID */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-1.5">
            <ShieldCheck className="size-3.5 text-accent" /> What this account is attempting to prove
          </CardTitle>
          <CardDescription>
            live progress vs frozen criteria P1–P6 (08-prereg) · statuses are telemetry only — the single verdict is
            the frozen eval script's alone on Dec 27 ≥14:00 UTC
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-0 pb-3">
          {!crit?.in_window && (
            <div className="mb-2 inline-flex w-fit items-center gap-1.5 self-start rounded-md bg-info-dim px-2 py-1 text-[10px] text-info ring-1 ring-info/25">
              <Wrench className="size-3" /> PRE-WARMUP — criterion meters unlock for fills landing after Dec 01 00:00 UTC
              (current trades still build the engine's live ledgers & telemetry)
            </div>
          )}
          <ProofRow
            tag="P1"
            def={P1_DEF}
            status={statusOf(crit, "P1")}
            main={
              <>
                <span className="flex items-baseline gap-1 text-[11px]">
                  <TrendingUp className="size-3 text-fg-dim" />
                  <b className="num text-base">
                    {(crit?.propt.exp_c ?? 0) >= 0 ? "+" : ""}{(crit?.propt.exp_c ?? 0).toFixed(3)}¢
                  </b>
                  <span className="text-fg-dim">realized per contract (PROPT band)</span>
                </span>
                <span className="num ml-auto text-[10px] text-fg-dim">
                  thr ≥ +{crit?.p1_thr.exp_c ?? .35}¢ · n {crit?.propt.ct.toFixed(0) ?? 0}/{crit?.p1_thr.ct ?? 8000} ct
                  ({crit?.propt.pct_of_ct_min ?? 0}%) · evs {crit?.propt.events ?? 0}/{crit?.p1_thr.events ?? 20}
                </span>
              </>
            }
            right={
              <div className="mt-1">
                <Progress value={crit?.propt.pct_of_ct_min ?? 0} tone="info" instant className="h-[3px]" />
                <div className="mt-1 flex justify-between num text-[9px] text-fg-dim">
                  <span>sample-size progress toward n≥8,000 PROPT ct</span>
                  <span>W/L {crit?.propt.wl[0] ?? 0}/{crit?.propt.wl[1] ?? 0}</span>
                </div>
              </div>
            }
          />
          <ProofRow
            tag="P2"
            def={P2_DEF}
            status={statusOf(crit, "P2")}
            main={
              (() => {
                const sw = crit?.sweep.exp_c ?? null;
                const pr = crit?.propt.exp_c ?? null;
                const sp = sw != null && pr != null ? sw - pr : null;
                return (
                  <span className="num text-[11px] text-fg-muted">
                    band spread Δexp{" "}
                    <b className={cn(sp != null && (sp >= 0 ? "text-success" : "text-danger"))}>
                      {sp != null ? `${sp >= 0 ? "+" : ""}${sp.toFixed(3)}¢` : "—"}
                    </b>{" "}
                    SWEEP ${(crit?.sweep.settled_pnl ?? 0).toFixed(2)} vs PROPT ${(crit?.propt.settled_pnl ?? 0).toFixed(2)}
                    <span className="text-fg-dim"> · truth bracket — the verdict rests on the PROPT side alone</span>
                  </span>
                );
              })()
            }
          />
          <ProofRow
            tag="P3"
            def={P3_DEF}
            status={statusOf(crit, "P3")}
            main={
              <>
                <DayDots days={crit?.days ?? {}} />
                <span className="num ml-auto text-[10px] text-fg-dim">
                  {(crit?.days_tot ?? 0) > 0 ? `${Math.round((100 * (crit?.days_pos ?? 0)) / (crit?.days_tot ?? 1))}% pos` : "—"}{" "}
                  ({crit?.days_pos ?? 0}/{crit?.days_tot ?? 0} days · thr ≥80%)
                </span>
              </>
            }
          />
          <ProofRow
            tag="P4"
            def={P4_DEF}
            status={p4status}
            main={
              <>
                <span className="flex items-baseline gap-1 text-[11px]">
                  <Lock className="size-3 text-fg-dim" />
                  <b className="num text-base">${(crit?.maxdd ?? 0).toFixed(2)}</b>
                  <span className="text-fg-dim">max peak-to-trough on realized equity</span>
                </span>
                <span className="num ml-auto text-[10px] text-fg-dim">
                  guard −${dep} · {dep + (crit?.maxdd ?? 0) > 0 ? `${(((dep + (crit?.maxdd ?? 0)) / dep) * 100).toFixed(0)}% room left` : "BREACHED"}
                </span>
              </>
            }
            right={<Progress value={Math.min(100, (-(crit?.maxdd ?? 0) / dep) * 100)} tone={-(crit?.maxdd ?? 0) > 0.7 * dep ? "warn" : "default"} instant className="mt-1 h-[3px]" />}
          />
          <ProofRow
            tag="P6·GLOBAL"
            def={P6_DEF}
            status={p6status}
            main={
              <span className="num text-[11px] text-fg-muted">
                gate ON-rate <b className={cn(onRate >= 0.25 && onRate <= 0.75 ? "text-success" : "text-warning")}>{(onRate * 100).toFixed(1)}%</b>
                <span className="text-fg-dim"> of {snap.on_total_dec.toLocaleString()} prints · guard [25%, 75%]</span>
              </span>
            }
          />
        </CardContent>
        <CardFooter>
          <StateDot tone="live" /> P2 & P5 report-only · P5 ops integrity runs engine-wide (see Overview bottom bar)
        </CardFooter>
      </Card>

      <Card className="flex-1">
        <CardHeader>
          <CardTitle className="flex items-center gap-1.5"><Radio className="size-3.5 text-accent" /> Activity — {tier}</CardTitle>
          <CardDescription>this account's ladder trips + engine-wide settle fetches</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4 pt-0">
          <ActivityFeed snap={snap} tier={tier} limit={5} />
          <NextUp snap={snap} tier={tier} />
        </CardContent>
      </Card>
      </div>
      <div className="flex flex-col gap-3">
      {/* deposit anatomy + bound books */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-1.5"><Wallet className="size-3.5 text-accent" /> Deposit anatomy & working design</CardTitle>
          <CardDescription>{an.working}</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-2.5">
          <div className="relative h-6 w-full overflow-hidden rounded-md bg-raised ring-1 ring-inset ring-line">
            <div className="absolute inset-y-0 left-0 flex">
              <div style={{ width: `${lonPct}%` }} className="h-full bg-accent transition-all duration-700" />
              <div style={{ width: `${shorPct}%` }} className="h-full bg-warning/70 transition-all duration-700" />
            </div>
            <div className="absolute inset-0 grid grid-cols-[auto_1fr_auto] items-center px-2 text-[9.5px] num">
              <span className={cn("font-medium", lonPct > 18 ? "text-background/90" : "text-accent")}>L ${an.long_cash.toFixed(2)} · {an.long_q.toFixed(1)}ct cash</span>
              <span className="truncate text-center text-fg-dim">FREE ${an.free.toFixed(2)} ({freePct.toFixed(1)}%)</span>
              <span className="text-warning font-medium">S ${an.short_margin.toFixed(2)} · {an.short_q.toFixed(1)}ct margin</span>
            </div>
          </div>
          {(["SWEEP", "PROPT"] as const).map((m) => (
            <BandRow key={m} name={m} led={tr.ledgers[m]} cap={CAPS[tier]} />
          ))}
          <div className="flex flex-col gap-1.5 border-t border-line pt-2.5">
            <div className="text-[9.5px] uppercase tracking-wider text-fg-dim">contracts consumed today · per ledger vs {CAPS[tier]}ct cap</div>
            <LedgerDay tr={tr} tier={tier} />
          </div>
          <div className="flex flex-wrap justify-between gap-x-3 text-[9.5px] num text-fg-dim">
            <span>fills {tr.fills_tot.toLocaleString()} · miss {tr.misses.toLocaleString()} · admitted {(fillRatio * 100).toFixed(1)}%</span>
            <span>
              WC-theo ${an.wc_theoretical} · @mix-max ${an.realistic_max_lock} · safety ×
              {an.safety_multiple != null ? an.safety_multiple.toFixed(2) : "—"}
            </span>
          </div>
        </CardContent>
      </Card>

      <TrajectoryPanel snap={snap} tier={tier} />
      </div>
      </div>

      <Holdings tier={tier} positions={myPositions} lots={myLots} />
    </>
  );
}

function TrajectoryPanel({ snap, tier }: { snap: Snapshot; tier: TierId }) {
  const [win, setWin] = React.useState<Win>("6H");
  const r = snap.rings_t?.[tier];
  const tr = snap.tiers[tier];
  const days = Object.entries(snap.day_realized?.[tier] ?? {}).sort(([a], [b]) => (a < b ? -1 : 1)).slice(-7);
  const sl = (p?: { t: number; v: number }[]) => (p?.length ? sliceRing(p, win) : []);
  const lk = sl(r?.lock_hist);
  const lkV = lk.map((p) => p.v);
  return (
    <Card className="flex flex-1 flex-col">
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <div>
          <CardTitle className="flex items-center gap-1.5"><LineChart className="size-3.5 text-accent" /> Performance</CardTitle>
          <CardDescription className="flex items-center gap-1.5"><AcctDot tier={tier} /> {tier} total · unrealized · settled</CardDescription>
        </div>
        <AnimatedSegmented
          size="xs"
          value={win}
          onChange={setWin as never}
          options={[{ value: "1H", label: "1H" }, { value: "6H", label: "6H" }, { value: "ALL", label: "ALL" }]}
        />
      </CardHeader>
      <CardContent className="flex flex-1 flex-col justify-between gap-3 pt-1">
        <div className="grid grid-cols-3 gap-2 text-[9.5px] uppercase tracking-wider text-fg-dim">
          {([
            ["total", totalPnl(tr)],
            ["unrealized", tr.unreal ?? 0],
            ["settled", tr.realized_settle],
          ] as const).map(([l, v]) => (
            <div key={l}>
              {l}
              <div className={cn("num text-[14px] font-semibold normal-case tracking-normal", v > 0 ? "text-success" : v < 0 ? "text-danger" : "text-foreground")}>
                {v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(2)}
              </div>
            </div>
          ))}
        </div>
        <MultiLine
          h={170}
          fmt={(v) => `$${v.toFixed(2)}`}
          series={[
            { key: "total", label: "total", color: ACCT_COLOR[tier], points: sl(r?.total) },
            { key: "unreal", label: "unrealized", color: "var(--color-info)", points: sl(r?.unreal) },
            { key: "eq", label: "settled", color: "var(--color-accent)", points: sl(r?.equity) },
          ]}
        />
        <div className="grid grid-cols-[1fr_auto] items-end gap-3 border-t border-line pt-2.5">
          <div className="flex flex-col gap-1">
            <div className="flex justify-between text-[9.5px] uppercase tracking-wider text-fg-dim">
              <span>committed $</span>
              <span className="num normal-case tracking-normal">
                now ${tr.lock.toFixed(2)}{lkV.length ? ` · hi $${Math.max(...lkV).toFixed(2)} · lo $${Math.min(...lkV).toFixed(2)}` : ""}
              </span>
            </div>
            {lk.length ? <MiniArea points={lk} h={32} tone="info" /> : <div className="h-8 skel rounded" />}
          </div>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <LadderChips rungs={snap.ladder?.[tier]} />
          <span className="num text-[9.5px] text-fg-dim">
            {days.length
              ? days.map(([d, v]) => `${d.slice(5)} ${v >= 0 ? "+" : ""}${v.toFixed(1)}`).join(" · ")
              : "no settled days yet"}
          </span>
        </div>
      </CardContent>
    </Card>
  );
}

function Holdings({ tier, positions, lots }: { tier: TierId; positions: Snapshot["positions"]; lots: NonNullable<Snapshot["lots"]> }) {
  const [tab, setTab] = React.useState<"EV" | "LOTS">("EV");
  return (
    <>
      <Card>
        <CardHeader className="flex-row items-center justify-between space-y-0 gap-3">
          <div>
            <CardTitle>{tab === "EV" ? "Event exposure" : "Open lots — strike grain"} · {tier} only</CardTitle>
            <CardDescription>
              {tab === "EV"
                ? `${positions.length} events holding open lots · SWEEP ct vs ${CONC[tier]}ct/event ceiling · exact committed $ both bands`
                : `${lots.length} strike markets · L=cash-long S=short-margined · avg entry · per band SWEEP|PROPT`}
            </CardDescription>
          </div>
          <AnimatedSegmented
            size="xs"
            value={tab}
            onChange={setTab as never}
            options={[{ value: "EV", label: "EVENTS" }, { value: "LOTS", label: "LOTS" }]}
          />
        </CardHeader>
        <CardContent className="pt-0">
          {tab === "LOTS" ? <LotsTable lots={lots} empty={`${tier} holds no open lots right now`} /> : positions.length === 0 ? (
            <div className="py-6 text-center text-[11px] text-fg-dim">{tier} holds no open events right now</div>
          ) : (
          <Table>
            <THead>
              <Tr>
                <Th>Event · City</Th>
                <Th>This acct q</Th>
                <Th>@ceiling</Th>
                <Th>Both bands</Th>
                <Th className="text-right">Committed $</Th>
                <Th>State</Th>
              </Tr>
            </THead>
            <TBody>
              {positions.map((p) => {
                const atCeil = p.q[tier] >= CONC[tier] * 0.999;
                return (
                  <Tr key={p.ev}>
                    <Td className="max-w-[220px]">
                      <div className="num text-[11px]">{p.ev}</div>
                      <div className="text-[9px] uppercase tracking-wide text-fg-dim">{p.city}</div>
                    </Td>
                    <Td className="num font-semibold">{p.q[tier].toFixed(1)}ct</Td>
                    <Td>
                      <div className="w-20"><Progress value={(p.q[tier] / CONC[tier]) * 100} tone={atCeil ? "warn" : "neutral"} instant className="h-[3px]" /></div>
                    </Td>
                    <Td className="num text-fg-muted">{(p.q_all?.[tier] ?? p.q[tier]).toFixed(1)}ct</Td>
                    <Td className="num text-right font-semibold">${(p.lock_t?.[tier] ?? 0).toFixed(2)}</Td>
                    <Td><Badge variant={atCeil ? "warning" : "success"}>{atCeil ? "PIN" : "RUNNING"}</Badge></Td>
                  </Tr>
                );
              })}
            </TBody>
          </Table>
          )}
        </CardContent>
      </Card>
    </>
  );
}
