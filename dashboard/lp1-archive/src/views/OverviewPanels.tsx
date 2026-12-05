import * as React from "react";
import { cn } from "@/lib/utils";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/card";
import { AnimatedSegmented } from "@/components/kokonutui/animated-segmented";
import { Tooltip, TooltipTrigger, TooltipContent } from "@/components/ui/tooltip";
import { MultiLine, type Series } from "@/components/charts/multi-line";
import {
  TIERS,
  DEP,
  ACCT_COLOR,
  AcctDot,
  InfoHint,
  LAUNCH_T,
  sliceRing,
  totalPnl,
  type Win,
} from "@/components/shared";
import type { Coverage, Point, Snapshot, TierId } from "@/lib/types";
import { Calculator, LineChart, Radio } from "lucide-react";

const money = (v: number, p = 2) => `${v < 0 ? "−" : v > 0 ? "+" : ""}$${Math.abs(v).toFixed(p)}`;
const pctS = (v: number, p = 2) => `${v < 0 ? "−" : v > 0 ? "+" : ""}${Math.abs(v).toFixed(p)}%`;
const tone = (v: number) => (v > 0 ? "text-success" : v < 0 ? "text-danger" : "text-fg-muted");

/* ------------------------------------------------------------------ */
/*  Performance — all three accounts on one chart, one colour each    */
/* ------------------------------------------------------------------ */

type Metric = "TOTAL" | "RET" | "UNREAL" | "UTIL";
const METRIC: Record<Metric, { label: string; desc: string; pct: boolean }> = {
  TOTAL: { label: "P&L $", desc: "settled + unrealized (mark-to-mid) $", pct: false },
  RET: { label: "RETURN %", desc: "total P&L ÷ deposit — compares accounts of different size", pct: true },
  UNREAL: { label: "UNREAL $", desc: "mark-to-mid of every lot not yet settled", pct: false },
  UTIL: { label: "COMMIT %", desc: "committed $ ÷ deposit", pct: true },
};

function seriesFor(snap: Snapshot, t: TierId, m: Metric, win: Win): Point[] {
  const r = snap.rings_t?.[t];
  const dep = DEP[t];
  const raw =
    m === "UTIL" ? (r?.lock_hist ?? []).map((p) => ({ t: p.t, v: (100 * p.v) / dep }))
    : m === "UNREAL" ? (r?.unreal ?? [])
    : m === "RET" ? (r?.total ?? []).map((p) => ({ t: p.t, v: (100 * p.v) / dep }))
    : (r?.total ?? []);
  return raw.length ? sliceRing(raw, win) : [];
}

export function PerformanceCard({ snap }: { snap: Snapshot | null }) {
  const [metric, setMetric] = React.useState<Metric>("TOTAL");
  const [win, setWin] = React.useState<Win>("6H");
  const series: Series[] = snap
    ? TIERS.map((t) => ({ key: t, label: t, color: ACCT_COLOR[t], points: seriesFor(snap, t, metric, win) }))
    : [];
  const fmt = METRIC[metric].pct ? (v: number) => `${v.toFixed(2)}%` : (v: number) => `$${v.toFixed(2)}`;
  return (
    <Card className="flex h-full flex-col">
      <CardHeader className="flex-row flex-wrap items-start justify-between gap-2 space-y-0">
        <div>
          <CardTitle className="flex items-center gap-1.5"><LineChart className="size-3.5 text-accent" /> Account performance</CardTitle>
          <CardDescription>{METRIC[metric].desc}</CardDescription>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <AnimatedSegmented
            size="xs"
            value={metric}
            onChange={setMetric as never}
            options={(Object.keys(METRIC) as Metric[]).map((k) => ({ value: k, label: METRIC[k].label }))}
          />
          <AnimatedSegmented
            size="xs"
            value={win}
            onChange={setWin as never}
            options={[{ value: "1H", label: "1H" }, { value: "6H", label: "6H" }, { value: "ALL", label: "ALL" }]}
          />
        </div>
      </CardHeader>
      <CardContent className="flex flex-1 flex-col gap-3 pt-1">
        <MultiLine series={series} h={210} fmt={fmt} />
        {snap && (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[520px] text-[11px]">
              <thead>
                <tr className="text-left text-[9.5px] uppercase tracking-wider text-fg-dim">
                  <th className="py-1 font-medium">Account</th>
                  <th className="py-1 text-right font-medium">Settled</th>
                  <th className="py-1 text-right font-medium">Unrealized</th>
                  <th className="py-1 text-right font-medium">Total</th>
                  <th className="py-1 text-right font-medium">On deposit</th>
                  <th className="py-1 text-right font-medium">On committed</th>
                </tr>
              </thead>
              <tbody className="num">
                {TIERS.map((t) => {
                  const tr = snap.tiers[t];
                  const tot = totalPnl(tr);
                  return (
                    <tr key={t} className="border-t border-line">
                      <td className="py-1.5">
                        <span className="flex items-center gap-1.5 font-sans font-semibold"><AcctDot tier={t} />{t}</span>
                      </td>
                      <td className={cn("py-1.5 text-right", tone(tr.realized_settle))}>{money(tr.realized_settle)}</td>
                      <td className={cn("py-1.5 text-right", tone(tr.unreal ?? 0))}>
                        {money(tr.unreal ?? 0)}
                        <span className="pl-1 text-[9px] text-fg-dim">{Math.round(100 * (tr.unreal_cov ?? 0))}% marked</span>
                      </td>
                      <td className={cn("py-1.5 text-right font-semibold", tone(tot))}>{money(tot)}</td>
                      <td className={cn("py-1.5 text-right", tone(tot))}>{pctS((100 * tot) / DEP[t])}</td>
                      <td className={cn("py-1.5 text-right", tone(tot))}>
                        {tr.lock > 0 ? pctS((100 * tot) / tr.lock, 1) : "—"}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </CardContent>
      <CardFooter>
        unrealized is mark-to-mid telemetry only — the frozen verdict counts settled results exclusively
      </CardFooter>
    </Card>
  );
}

/* ------------------------------------------------------------------ */
/*  Variance calculator                                               */
/* ------------------------------------------------------------------ */

/** standard normal CDF (Abramowitz–Stegun 7.1.26) */
function Phi(z: number) {
  const t = 1 / (1 + 0.3275911 * Math.abs(z) / Math.SQRT2);
  const y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-(z * z) / 2);
  return z >= 0 ? 0.5 * (1 + y) : 0.5 * (1 - y);
}

function Field({
  label,
  hint,
  value,
  onChange,
  step,
  suffix,
}: {
  label: string;
  hint: string;
  value: number;
  onChange: (v: number) => void;
  step: number;
  suffix?: string;
}) {
  return (
    <label className="flex min-w-0 flex-col gap-1">
      <span className="flex items-center gap-1 text-[9.5px] uppercase tracking-wider text-fg-dim">
        {label}
        <Tooltip>
          <TooltipTrigger asChild><span><InfoHint /></span></TooltipTrigger>
          <TooltipContent>{hint}</TooltipContent>
        </Tooltip>
      </span>
      <span className="flex items-center rounded-md bg-raised ring-1 ring-line focus-within:ring-accent/50">
        <input
          type="number"
          step={step}
          value={Number.isFinite(value) ? value : 0}
          onChange={(e) => onChange(parseFloat(e.target.value))}
          className="num w-full min-w-0 bg-transparent px-2 py-1.5 text-[12px] outline-none"
        />
        {suffix && <span className="pr-2 text-[10px] text-fg-dim">{suffix}</span>}
      </span>
    </label>
  );
}

interface VarOut { N: number; E: number; sd: number; lo: number; hi: number; pLoss: number; pRuin: number; nNeed: number; z: number }

function compute(edgeC: number, pC: number, k: number, days: number, ctPerDay: number, dep: number): VarOut {
  const edge = Math.max(0, edgeC) / 100;               // $ per contract
  const p = Math.min(0.99, Math.max(0.01, pC / 100));
  const s2 = p * (1 - p);                               // $² per contract (binary payoff)
  const kk = Math.max(1, k);
  const N = Math.max(0, ctPerDay) * Math.max(0, days);
  const E = edge * N;
  const sd = Math.sqrt(N * kk * s2);                    // contracts in one event move together → ×k
  const z = sd > 0 ? E / sd : 0;
  return {
    N, E, sd, z,
    lo: E - 1.96 * sd,
    hi: E + 1.96 * sd,
    pLoss: sd > 0 ? Phi(-z) : E > 0 ? 0 : 1,
    pRuin: edge > 0 ? Math.min(1, Math.exp((-2 * edge * dep) / (kk * s2))) : 1, // P(drawdown ever ≥ deposit)
    nNeed: edge > 0 ? Math.ceil((1.96 ** 2 * kk * s2) / edge ** 2) : Infinity,
  };
}

export function VarianceCalculator({ snap }: { snap: Snapshot | null }) {
  const [edgeC, setEdge] = React.useState(0.35);
  const [pC, setP] = React.useState(50);
  const [k, setK] = React.useState(10);
  const [days, setDays] = React.useState(26);
  // contracts/day per account — prefilled once from the observed fill pace, then user-editable
  const [rate, setRate] = React.useState<Record<TierId, number> | null>(null);
  React.useEffect(() => {
    if (!snap || rate) return;
    const upDays = Math.max(1 / 24, (snap.t - LAUNCH_T) / 86400);
    const obs = (t: TierId) => {
      const tr = snap.tiers[t];
      const ct = tr.open + (tr.pending?.ct ?? 0);
      return Math.max(1, Math.round(ct / upDays));
    };
    setRate({ T600: obs("T600"), T1000: obs("T1000"), T2500: obs("T2500") });
  }, [snap, rate]);

  const out = rate ? TIERS.map((t) => ({ t, o: compute(edgeC, pC, k, days, rate[t], DEP[t]) })) : [];
  const ext = Math.max(1, ...out.flatMap(({ o }) => [Math.abs(o.lo), Math.abs(o.hi)]));
  const X = (v: number) => 50 + (v / ext) * 50;

  return (
    <Card className="flex flex-col">
      <CardHeader>
        <CardTitle className="flex items-center gap-1.5"><Calculator className="size-3.5 text-accent" /> Variance calculator</CardTitle>
        <CardDescription>
          what the P-window could plausibly return per account, and how much sample it takes to tell edge from noise
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-1 flex-col gap-3.5 pt-1">
        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
          <Field label="Edge" suffix="¢/ct" step={0.05} value={edgeC} onChange={setEdge}
            hint="Expected profit per contract. 0.35¢ is the frozen P1 threshold." />
          <Field label="Avg price" suffix="¢" step={1} value={pC} onChange={setP}
            hint="Typical entry price. A $1 binary contract at price p has σ = √(p(1−p)) dollars; 50¢ is the worst case (σ = $0.50)." />
          <Field label="Cluster" suffix="ct/event" step={1} value={k} onChange={setK}
            hint="Contracts that settle together on one event behave as one bet. Variance scales up by this factor." />
          <Field label="Horizon" suffix="days" step={1} value={days} onChange={setDays}
            hint="P-window Dec 01–26 is 26 days." />
        </div>
        {rate && (
          <div className="grid grid-cols-3 gap-2.5">
            {TIERS.map((t) => (
              <Field key={t} label={`${t} pace`} suffix="ct/day" step={10} value={rate[t]}
                onChange={(v) => setRate({ ...rate, [t]: v })}
                hint="Contracts settled per day. Prefilled from this account's observed pace since launch (open + awaiting settlement ÷ uptime) — early numbers are noisy." />
            ))}
          </div>
        )}

        {/* 95% range bars on one shared axis */}
        <div className="flex flex-col gap-2 rounded-md bg-raised/50 p-3 ring-1 ring-line">
          <div className="flex justify-between text-[9.5px] uppercase tracking-wider text-fg-dim">
            <span>95% range of P&L over horizon</span>
            <span className="num normal-case tracking-normal">axis ±${ext.toFixed(0)}</span>
          </div>
          {out.map(({ t, o }) => (
            <div key={t} className="grid grid-cols-[56px_1fr] items-center gap-2">
              <span className="flex items-center gap-1.5 text-[11px] font-semibold"><AcctDot tier={t} />{t}</span>
              <div className="relative h-5">
                <div className="absolute inset-y-0 left-1/2 w-px bg-line-2" />
                <div
                  className="absolute top-1/2 h-2 -translate-y-1/2 rounded-full opacity-35"
                  style={{ left: `${X(o.lo)}%`, width: `${X(o.hi) - X(o.lo)}%`, background: ACCT_COLOR[t] }}
                />
                <div
                  className="absolute top-1/2 size-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-surface"
                  style={{ left: `${X(o.E)}%`, background: ACCT_COLOR[t] }}
                />
              </div>
            </div>
          ))}
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[520px] text-[11px]">
            <thead>
              <tr className="text-left text-[9.5px] uppercase tracking-wider text-fg-dim">
                <th className="py-1 font-medium">Account</th>
                <th className="py-1 text-right font-medium">Contracts</th>
                <th className="py-1 text-right font-medium">Expected</th>
                <th className="py-1 text-right font-medium">±1σ</th>
                <th className="py-1 text-right font-medium">95% range</th>
                <th className="py-1 text-right font-medium">P(loss)</th>
                <th className="py-1 text-right font-medium">P(DD ≥ dep)</th>
              </tr>
            </thead>
            <tbody className="num">
              {out.map(({ t, o }) => (
                <tr key={t} className="border-t border-line">
                  <td className="py-1.5"><span className="flex items-center gap-1.5 font-sans font-semibold"><AcctDot tier={t} />{t}</span></td>
                  <td className="py-1.5 text-right">{Math.round(o.N).toLocaleString()}</td>
                  <td className={cn("py-1.5 text-right font-semibold", tone(o.E))}>{money(o.E)}</td>
                  <td className="py-1.5 text-right text-fg-muted">${o.sd.toFixed(2)}</td>
                  <td className="py-1.5 text-right text-fg-muted">{money(o.lo, 0)} … {money(o.hi, 0)}</td>
                  <td className={cn("py-1.5 text-right", o.pLoss > 0.25 ? "text-warning" : "")}>{(100 * o.pLoss).toFixed(1)}%</td>
                  <td className={cn("py-1.5 text-right", o.pRuin > 0.05 ? "text-danger" : "text-fg-muted")}>
                    {o.pRuin < 0.0001 ? "<0.01%" : `${(100 * o.pRuin).toFixed(2)}%`}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {out[0] && (
          <div className="mt-auto rounded-md bg-accent-dim px-3 py-2 text-[11px] text-fg-muted ring-1 ring-accent/20">
            To separate a <b className="num text-foreground">{edgeC}¢</b> edge from zero at 95% confidence, an account needs about{" "}
            <b className="num text-accent">{Number.isFinite(out[0].o.nNeed) ? out[0].o.nNeed.toLocaleString() : "∞"}</b> contracts
            {Number.isFinite(out[0].o.nNeed) && (
              <> — {TIERS.map((t, i) => {
                const d = rate ? out[i].o.nNeed / Math.max(1, rate[t]) : Infinity;
                return <span key={t} className="num">{i ? " · " : ""}{t} ≈{Number.isFinite(d) ? (d < 1 ? "<1" : d.toFixed(0)) : "∞"}d</span>;
              })} at current pace</>
            )}
            .
          </div>
        )}
      </CardContent>
      <CardFooter>
        normal approximation · events treated as independent clusters · P(DD ≥ dep) is the long-run bound e^(−2·edge·D / kσ²)
      </CardFooter>
    </Card>
  );
}


/* ------------------------------------------------------------------ */
/*  Engine coverage — gaps in the tape and what they cost             */
/* ------------------------------------------------------------------ */

const utc = (s: number) => new Date(s * 1000).toISOString().slice(5, 16).replace("T", " ");
const dur = (s: number) => (s >= 86400 ? `${(s / 86400).toFixed(1)}d` : s >= 3600 ? `${(s / 3600).toFixed(1)}h` : `${Math.round(s / 60)}m`);
const kfmt = (n: number) => (Math.abs(n) >= 10000 ? `${(n / 1000).toFixed(1)}k` : Math.round(n).toLocaleString());

function Stat({ label, value, sub, tone }: { label: string; value: React.ReactNode; sub?: string; tone?: string }) {
  return (
    <div className="flex min-w-0 flex-col gap-0.5 rounded-md bg-raised/50 px-3 py-2 ring-1 ring-line">
      <span className="text-[9.5px] uppercase tracking-wider text-fg-dim">{label}</span>
      <span className={cn("num text-lg font-semibold leading-none heading", tone)}>{value}</span>
      {sub && <span className="truncate text-[10px] text-fg-dim">{sub}</span>}
    </div>
  );
}

/** one bar from launch to now; red segments are gaps, the open one pulses */
function CoverageStrip({ cov, now }: { cov: Coverage; now: number }) {
  const span = Math.max(1, now - cov.since);
  const X = (t: number) => `${(100 * Math.min(1, Math.max(0, (t - cov.since) / span))).toFixed(3)}%`;
  const W = (a: number, b: number) => `${Math.max(0.15, (100 * (b - a)) / span).toFixed(3)}%`;
  const ticks: number[] = [];
  for (let d = Math.ceil(cov.since / 86400) * 86400; d < now; d += 86400) ticks.push(d);
  return (
    <div className="flex flex-col gap-1">
      <div className="relative h-4 overflow-hidden rounded-sm bg-success/25 ring-1 ring-line">
        {cov.gaps.map((g, i) => (
          <Tooltip key={i}>
            <TooltipTrigger asChild>
              <div
                className={cn("absolute inset-y-0 cursor-help bg-danger", g.open && "animate-pulse")}
                style={{ left: X(g.a), width: W(g.a, g.b) }}
              />
            </TooltipTrigger>
            <TooltipContent>
              {utc(g.a)} → {g.open ? "now" : utc(g.b)} UTC · {dur(g.dur_s)} · ≈{kfmt(g.exp_fills)} fills / {kfmt(g.exp_ct)} ct unobserved
            </TooltipContent>
          </Tooltip>
        ))}
        {ticks.map((t) => (
          <div key={t} className="absolute inset-y-0 w-px bg-surface/70" style={{ left: X(t) }} />
        ))}
      </div>
      <div className="flex justify-between text-[9px] num text-fg-dim">
        <span>{utc(cov.since)} launch</span>
        <span>UTC day ticks</span>
        <span>now</span>
      </div>
    </div>
  );
}

export function CoverageCard({ snap }: { snap: Snapshot | null }) {
  const cov = snap?.coverage;
  if (!snap || !cov) return null;
  const open = cov.gaps.find((g) => g.open);
  const peak = Math.max(1, ...cov.rate_fph);
  return (
    <Card className="flex flex-col">
      <CardHeader className="flex-row flex-wrap items-start justify-between gap-2 space-y-0">
        <div>
          <CardTitle className="flex items-center gap-1.5"><Radio className="size-3.5 text-accent" /> Engine coverage</CardTitle>
          <CardDescription>
            where the tape has holes and what the study did not get to observe because of them
          </CardDescription>
        </div>
        {open ? (
          <span className="inline-flex items-center gap-1.5 rounded-full bg-danger-dim px-2 py-0.5 text-[10.5px] font-medium text-danger ring-1 ring-danger/30">
            <span className="size-1.5 animate-pulse rounded-full bg-danger" /> engine down {dur(open.dur_s)}
          </span>
        ) : (
          <span className="inline-flex items-center gap-1.5 rounded-full bg-success-dim px-2 py-0.5 text-[10.5px] font-medium text-success ring-1 ring-success/30">
            <span className="size-1.5 rounded-full bg-success" /> recording
          </span>
        )}
      </CardHeader>
      <CardContent className="flex flex-col gap-3 pt-1">
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          <Stat label="uptime since launch" value={`${cov.uptime_pct.toFixed(1)}%`} sub={`${dur(cov.down_s)} down of ${dur(cov.span_s)}`} tone={cov.uptime_pct < 95 ? "text-warning" : "text-success"} />
          <Stat label="gaps" value={cov.n_gaps} sub={`longer than 10 min`} />
          <Stat label="fills unobserved" value={`≈${kfmt(cov.lost_fills)}`} sub="SWEEP + PROPT, est." tone={cov.lost_fills > 0 ? "text-danger" : undefined} />
          <Stat label="contracts unobserved" value={`≈${kfmt(cov.lost_ct)}`} sub="Σ quantity, est." tone={cov.lost_ct > 0 ? "text-danger" : undefined} />
        </div>

        <CoverageStrip cov={cov} now={snap.t} />

        {cov.gaps.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[480px] text-[11px]">
              <thead>
                <tr className="text-left text-[9.5px] uppercase tracking-wider text-fg-dim">
                  <th className="py-1 font-medium">Gap (UTC)</th>
                  <th className="py-1 text-right font-medium">Length</th>
                  <th className="py-1 text-right font-medium">Fills est.</th>
                  <th className="py-1 text-right font-medium">Contracts est.</th>
                  <th className="py-1 text-right font-medium">Status</th>
                </tr>
              </thead>
              <tbody className="num">
                {[...cov.gaps].reverse().map((g, i) => (
                  <tr key={i} className="border-t border-line">
                    <td className="py-1.5">{utc(g.a)} → {g.open ? "now" : utc(g.b)}</td>
                    <td className="py-1.5 text-right">{dur(g.dur_s)}</td>
                    <td className="py-1.5 text-right text-danger">−{Math.round(g.exp_fills).toLocaleString()}</td>
                    <td className="py-1.5 text-right text-danger">−{Math.round(g.exp_ct).toLocaleString()}</td>
                    <td className="py-1.5 text-right">
                      {g.open
                        ? <span className="text-danger">down</span>
                        : <span className="text-fg-muted">recovered</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* hour-of-day fill profile the estimate is built from */}
        <div className="flex flex-col gap-1 rounded-md bg-raised/50 p-3 ring-1 ring-line">
          <div className="flex justify-between text-[9.5px] uppercase tracking-wider text-fg-dim">
            <span>expected fills per hour by UTC clock-hour</span>
            <span className="num normal-case tracking-normal">from {cov.profile_h.toFixed(0)}h of up-time</span>
          </div>
          <div className="grid h-10 grid-cols-24 items-end gap-px">
            {cov.rate_fph.map((r, h) => (
              <Tooltip key={h}>
                <TooltipTrigger asChild>
                  <div className="cursor-help rounded-t-[1px] bg-accent/60 hover:bg-accent" style={{ height: `${Math.max(3, (100 * r) / peak)}%` }} />
                </TooltipTrigger>
                <TooltipContent>{String(h).padStart(2, "0")}:00 UTC · {Math.round(r).toLocaleString()} fills/h</TooltipContent>
              </Tooltip>
            ))}
          </div>
          <div className="flex justify-between text-[9px] num text-fg-dim"><span>00</span><span>06</span><span>12</span><span>18</span><span>23</span></div>
        </div>
      </CardContent>
      <CardFooter>
        {cov.basis} · paper only: nothing was lost in money, these are observations the verdict will not have
      </CardFooter>
    </Card>
  );
}
