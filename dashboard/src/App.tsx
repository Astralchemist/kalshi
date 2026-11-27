import * as React from "react";
import { useSnapshot } from "@/hooks/useSnapshot";
import { KpiCard } from "@/components/reui/kpi-card";
import { NumberTicker } from "@/components/kokonutui/number-ticker";
import { AnimatedSegmented } from "@/components/kokonutui/animated-segmented";
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/card";
import { Badge, StateDot } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Table, THead, Th, Tr, TBody, Td } from "@/components/ui/table";
import { Tooltip, TooltipTrigger, TooltipContent } from "@/components/ui/tooltip";
import { MiniArea } from "@/components/charts/mini-area";
import type { Snapshot, TierId, EventRow, MarketRow, LotRow, LadderRung } from "@/lib/types";
import { cn } from "@/lib/utils";
import {
  Activity,
  ArrowUpRight,
  Cpu,
  Database,
  Layers,
  Layers3,
  Radio,
  ShieldCheck,
  Snowflake,
  Wallet,
} from "lucide-react";

const TIERS: TierId[] = ["T600", "T1000", "T2500"];
const DEP: Record<TierId, number> = { T600: 600, T1000: 1000, T2500: 2500 };
const CAPS: Record<TierId, number> = { T600: 80, T1000: 400, T2500: 1000 };

/* ---------- helpers ---------- */

const fmtBA = (v: number | null) => (v == null ? "—" : `${(v * 100).toFixed(0)}¢`);
const hoursOf: Record<"1H" | "6H" | "ALL", number> = { "1H": 1, "6H": 6, ALL: 720 };
function sliceRing<T extends { t: number }>(ring: T[], win: keyof typeof hoursOf): T[] {
  if (!ring.length) return [];
  const cut = Date.now() / 1000 - hoursOf[win] * 3600;
  const s = ring.filter((p) => p.t >= cut);
  return s.length > 1 ? s : [s[0], ring.at(-1)!];
}

function HitShare({ share }: { share: number }) {
  return (
    <div className="flex items-center gap-1.5">
      <span className={cn("num text-[11px]", share > 0.7 ? "text-warning" : "")}>
        {(share * 100).toFixed(0)}%
      </span>
      <div className="relative h-[5px] w-10 rounded-full bg-raised ring-1 ring-inset ring-line overflow-hidden">
        <div
          className="absolute inset-y-0 left-0 rounded-full bg-accent"
          style={{ width: `${Math.min(100, share * 100)}%`, transition: "width .6s cubic-bezier(.16,1,.3,1)" }}
        />
      </div>
    </div>
  );
}

/* ---------- Band 0 · Context bar ---------- */

function ContextBar({ snap, age }: { snap: Snapshot | null; age: number }) {
  const live = age <= 15;
  const days = snap?.days_to_verdict;
  return (
    <div className="sticky top-0 z-40 flex flex-wrap items-center gap-2 border-b border-line bg-background/85 px-4 py-2.5 backdrop-blur-md">
      <div className="flex items-center gap-2">
        <span className="grid size-6 place-items-center rounded-md bg-accent-dim ring-1 ring-accent/30">
          <Activity className="size-3.5 text-accent" />
        </span>
        <span className="text-[13px] font-semibold heading tracking-tight">LP1 · Live Paper Desk</span>
        <Badge variant="outline" className="hidden sm:inline-flex">RUN&nbsp;#32</Badge>
      </div>
      <div className="ml-auto flex items-center gap-1.5 text-[11px]">
        <Badge variant={snap?.regime === "XMASWK" ? "warning" : "default"}>
          <Snowflake className="size-3" /> {snap?.regime ?? "—"}
        </Badge>
        <Badge variant={(days ?? 99) <= 10 ? "accent" : "info"}>
          verdict <span className="num font-semibold">DEC 27</span>
          {days != null && <span className="text-fg-muted num">· D{String(Math.max(0, days)).padStart(2, "0")}</span>}
        </Badge>
        <Badge variant={live ? "success" : "danger"} className="gap-1.5">
          <StateDot tone={live ? "live" : "err"} />
          <span className="num">{live ? `${age}s ago` : `stale ${age}s`}</span>
        </Badge>
      </div>
    </div>
  );
}

/* ---------- Band 1 · KPI row ---------- */

function SkeletonKpis() {
  return (
    <>
      {[0, 1, 2, 3].map((i) => (
        <div key={i} className="h-[108px] rounded-[var(--radius)] ring-1 ring-line skel" />
      ))}
    </>
  );
}

function KpiBand({ snap, basis }: { snap: Snapshot | null; basis: "SETTLE" | "MID" }) {
  if (!snap) return <SkeletonKpis />;
  const k = snap.kpi;
  const pnlShown = basis === "SETTLE" ? k.realized_settle : (snap.rings.mid_now.at(-1)?.v ?? 0);
  const onRate = snap.on_rate_1h;
  return (
    <>
      <KpiCard
        icon={<Wallet />}
        eyebrow="Capital"
        title={`Notional deposit base $${k.deposits_tot.toLocaleString()} · zero money is live`}
        value={<NumberTicker value={k.lock_tot} prefix="$" precision={2} />}
        delta={null}
        sub={
          <>
            locked now ·{" "}
            <b className="num">{(100 * k.lock_pct_base).toFixed(1)}%</b> of base · WC posted{" "}
            <span className="num">${k.worst_case_tot.toFixed(0)}</span> · free{" "}
            <span className="num">${(k.deposits_tot - k.lock_tot).toFixed(2)}</span>
          </>
        }
        tone="accent"
      />
      <KpiCard
        icon={<Layers3 />}
        eyebrow="Exposure"
        title="Contracts accumulated across all six ledgers right now"
        value={
          <>
            <NumberTicker value={k.open_ct} precision={0} />{" "}
            <span className="text-fg-dim text-xs">/ {k.cap_tot_all.toLocaleString()} ct cap</span>
          </>
        }
        delta={null}
        sub={
          <div className="flex items-center gap-2">
            <Progress
              value={k.cap_tot_all ? (k.open_ct / k.cap_tot_all) * 100 : 0}
              tone={k.open_ct / Math.max(k.cap_tot_all, 1) > 0.92 ? "warn" : "neutral"}
              instant
              className="h-1 w-16"
            />
            <span className="num text-fg-dim">
              fills <b>{k.wl[0] + k.wl[1]}</b> released
            </span>
          </div>
        }
        tone="info"
      />
      <KpiCard
        icon={<ArrowUpRight />}
        eyebrow="Paper P&L"
        title={
          basis === "SETTLE"
            ? "Settled-realized $ via next-morning settled EVs (lags ~1 day)"
            : "Mark-to-mid of open exposure right now (telemetry)"
        }
        value={<NumberTicker value={pnlShown} prefix="$" precision={2} plus />}
        delta={null}
        sub={
          basis === "SETTLE" ? (
            <span>
              released lots W<span className="num"><b>{k.wl[0]}</b></span> / L
              <span className="num"><b>{k.wl[1]}</b></span>
              {" · "}MID-now view adds lag-free telemetry
            </span>
          ) : (
            "unrealized; settles confirm each morning 13:30Z"
          )
        }
        tone={pnlShown >= 0 ? "success" : "warning"}
      />
      <KpiCard
        icon={<ShieldCheck />}
        eyebrow="Gate health"
        title="Quoting switch ON-rate over recent prints; frozen P6 guard band [25%..75%]"
        value={<NumberTicker value={onRate * 100} suffix="%" precision={1} />}
        delta={null}
        sub={
          <>
            prints seen <span className="num">{snap.on_total_dec.toLocaleString()}</span> · OFF chase{" "}
            <span className="num">{snap.off_chase_1h}</span> / thin{" "}
            <span className="num">{snap.off_thin_1h}</span> / min
          </>
        }
        tone={onRate > 0.25 && onRate < 0.75 ? "success" : "warning"}
      />
    </>
  );
}

/* ---------- Band 2 · Narrative + charts ---------- */

/* Band-row inside a tier's anatomy: one bound-book (SWEEP | PROPT) */
function BandRow({ name, led, cap }: { name: "SWEEP" | "PROPT"; led: { q_open: number; lock: number; long_q?: number; short_q?: number; n_ev: number; fills: number }; cap: number }) {
  const Lq = led.long_q ?? 0, Sq = led.short_q ?? 0, q = led.q_open;
  return (
    <div className="flex items-center gap-2 text-[10px]">
      <span className={cn("w-11 shrink-0 font-semibold", name === "SWEEP" ? "text-accent" : "text-info")}>
        {name}
      </span>
      <div className="flex min-w-0 flex-1 items-center gap-1.5">
        <div title={`LONG ${Lq.toFixed(1)}ct · cash paid`}>
          <Progress value={q ? (Lq / Math.max(q, .01)) * 100 : 0} tone="default" instant className="h-[4px] w-full min-w-9" />
          <span className="num block pt-0.5 leading-none text-fg-dim">L {Lq.toFixed(1)}</span>
        </div>
        <div title={`SHORT ${Sq.toFixed(1)}ct · margin posted`} className="w-full">
          <Progress value={q ? (Sq / Math.max(q, .01)) * 100 : 0} tone="warn" instant className="h-[4px] w-full" />
          <span className="num block pt-0.5 leading-none text-fg-dim">S {Sq.toFixed(1)}</span>
        </div>
        <span className="num ml-auto shrink-0 text-right font-semibold">
          ${led.lock.toFixed(2)}
          <span className="block font-normal text-fg-dim">{q.toFixed(0)}/{cap}ct</span>
        </span>
      </div>
    </div>
  );
}

function LadderChips({ rungs }: { rungs?: Record<"day" | "week" | "month", LadderRung> }) {
  if (!rungs) return null;
  const label = { day: "D", week: "W", month: "M" } as const;
  return (
    <div className="flex flex-wrap gap-1">
      {(["day", "week", "month"] as const).map((k) => {
        const r = rungs[k];
        const trip = r.tripped;
        return (
          <Tooltip key={k}>
            <TooltipTrigger asChild>
              <span
                className={cn(
                  "inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[9.5px] num ring-1",
                  trip ? "bg-danger-dim text-danger ring-danger/30"
                    : r.used > 0.6 ? "bg-warning-dim text-warning ring-warning/25"
                    : "bg-raised text-fg-dim ring-line",
                )}
              >
                {label[k]}<span className="font-semibold">${Math.abs(r.thr).toFixed(0)}</span>
                <span className={r.val < 0 ? "text-danger" : "text-fg-muted"}>{r.val >= 0 ? "+" : ""}{r.val.toFixed(1)}</span>
              </span>
            </TooltipTrigger>
            <TooltipContent>
              virtual-ladder {k}: settle-basis ${r.val.toFixed(2)} vs threshold ${r.thr.toFixed(2)}
              ({Math.round(r.used * 100)}% of rung consumed{trip ? ` · TRIPPED ×${r.trips}` : ""}). Paper mode
              never halts — trips are telemetry for sizing real halt rules.
            </TooltipContent>
          </Tooltip>
        );
      })}
    </div>
  );
}

function CapitalBaseCard({ snap }: { snap: Snapshot | null }) {
  if (!snap) return <div className="min-h-[320px] rounded-[var(--radius)] ring-1 ring-line skel" />;
  const k = snap.kpi;
  return (
    <Card className="flex flex-col dotgrid">
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <div>
          <CardTitle>Notional deposits — full grain</CardTitle>
          <CardDescription>
            exact venue economics: LONGS pay p·ct cash upfront; SHORTS post (1−p)·ct margin · one deposit backs both bound-books
          </CardDescription>
        </div>
        <Badge variant="accent"><Wallet className="size-3" /> ${k.deposits_tot.toLocaleString()}</Badge>
      </CardHeader>
      <CardContent className="flex flex-1 flex-col gap-3.5 pt-1">
        {TIERS.map((t) => {
          const tr = snap.tiers[t];
          const an = tr.anatomy;
          const util = CAPS[t] > 0 ? (tr.open / CAPS[t]) * 100 : 0;
          const freePct = 100 * an.free / tr.deposit;
          const lonPct = 100 * an.long_cash / tr.deposit;
          const shorPct = 100 * an.short_margin / tr.deposit;
          return (
            <div key={t} className="flex flex-col gap-1.5 border-b border-line pb-3 last:border-0 last:pb-0">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="text-[12px] font-semibold heading">{t}</span>
                  <Badge variant="outline" className="px-1.5 py-0 text-[9.5px] num">${tr.deposit}</Badge>
                  {util >= 99 && <Badge variant="warning" className="px-1.5 py-0 text-[9.5px]">CAP-PINNED</Badge>}
                  <span className="hidden xl:inline-flex"><LadderChips rungs={snap.ladder?.[t]} /></span>
                </div>
                <div className="flex shrink-0 items-baseline gap-2">
                  <span className="num text-sm font-semibold">${an.committed.toFixed(2)}</span>
                  <span className="num text-[10px] text-fg-dim">
                    committed · {100 - freePct > 0 ? (100 * an.committed / tr.deposit).toFixed(1) : "0"}% of dep
                  </span>
                  <Tooltip>
                    <TooltipTrigger asChild><InfoHint /></TooltipTrigger>
                    <TooltipContent>{an.working}</TooltipContent>
                  </Tooltip>
                </div>
              </div>

              {/* deposit split bar */}
              <div className="relative h-4 w-full overflow-hidden rounded-md bg-raised ring-1 ring-inset ring-line">
                <div className="absolute inset-y-0 left-0 flex">
                  <div style={{ width: `${lonPct}%` }} className="h-full bg-accent transition-all duration-700" />
                  <div style={{ width: `${shorPct}%` }} className="h-full bg-warning/70 transition-all duration-700" />
                </div>
                <div className="absolute inset-0 grid grid-cols-[auto_1fr_auto] items-center px-1.5 text-[9px] num">
                  <span className="text-background/90 font-medium">
                    L${an.long_cash.toFixed(2)}·{an.long_q.toFixed(1)}ct
                  </span>
                  <span className="truncate text-center text-fg-dim">
                    FREE ${an.free.toFixed(2)} ({freePct.toFixed(1)}%)
                  </span>
                  <span className="text-warning font-medium">
                    S${an.short_margin.toFixed(2)}·{an.short_q.toFixed(1)}ct
                  </span>
                </div>
              </div>

              {/* bound-book rows */}
              <div className="grid gap-1 pl-0">
                {(["SWEEP", "PROPT"] as const).map((m) => (
                  <BandRow key={m} name={m} led={tr.ledgers[m]} cap={CAPS[t]} />
                ))}
              </div>

              <div className="flex flex-wrap justify-between gap-x-3 text-[9.5px] num text-fg-dim">
                <span>fills {tr.fills_tot.toLocaleString()} · miss {tr.misses.toLocaleString()} · W/L {tr.wl[0]}/{tr.wl[1]}</span>
                <span>
                  WC-theo ${an.wc_theoretical} · @mix-max ${an.realistic_max_lock} ·{" "}
                  safety ×{an.safety_multiple != null ? an.safety_multiple.toFixed(2) : "—"}
                </span>
                <span className="max-w-full truncate">
                  real <span className={(tr.realized_settle >= 0 ? "text-success" : "text-danger")}>${tr.realized_settle.toFixed(2)}</span>
                </span>
              </div>
              <div className="xl:hidden"><LadderChips rungs={snap.ladder?.[t]} /></div>
            </div>
          );
        })}
        <div className="mt-1 grid grid-cols-3 gap-2 border-t border-line pt-2.5">
          {[
            ["deposits", `$${k.deposits_tot}`],
            ["committed", `$${k.lock_tot.toFixed(0)}`],
            ["free", `$${(k.deposits_tot - k.lock_tot).toFixed(0)}`],
          ].map(([l, v]) => (
            <div key={l}>
              <div className="text-sm font-semibold num">{v}</div>
              <div className="text-[9.5px] uppercase tracking-wider text-fg-dim">{l}</div>
            </div>
          ))}
        </div>
        <div className="mt-auto flex flex-col gap-0.5 border-t border-line pt-2.5">
          <div className="flex items-center gap-1.5 pb-1 text-[9.5px] uppercase tracking-wider text-fg-dim">
            <Radio className="size-3" /> activity
          </div>
          {[...(snap.activity.slice(-4))].reverse().map((a, i) => (
            <div key={i} className="cell text-[10.5px] text-fg-muted">
              <span className="num text-fg-dim">{new Date(a.t * 1000).toISOString().slice(11, 19)}</span>{" "}
              <b className="font-medium">{a.kind}</b> · {a.msg}
            </div>
          ))}
        </div>
      </CardContent>
      <CardFooter>
        <span className="inline-flex items-center gap-1.5">
          <StateDot tone="live" /> LP1 frozen criteria P1–P6 →{" "}
          <code className="text-foreground/85">08-prereg/PREREGISTERED_live_paper.md</code>
        </span>
      </CardFooter>
    </Card>
  );
}

const InfoHint = () => (<span className="grid size-3.5 place-items-center rounded-full bg-raised ring-1 ring-line text-[8px] font-semibold text-fg-dim">i</span>);

function EquityCard({ snap, win }: { snap: Snapshot | null; win: "1H" | "6H" | "ALL" }) {
  const pts = sliceRing(snap?.rings.equity ?? [], win);
  const last = pts.at(-1)?.v ?? 0;
  const d = last - (pts[0]?.v ?? 0);
  return (
    <Card className="flex flex-col">
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <div>
          <CardTitle>Paper equity</CardTitle>
          <CardDescription>SETTLE-realized cum$ (daily steps) + engine pulse lanes</CardDescription>
        </div>
        <AnimatedSegmented
          size="xs"
          value={win}
          onChange={win as never}
          options={[
            { value: "1H", label: "1H" },
            { value: "6H", label: "6H" },
            { value: "ALL", label: "ALL" },
          ]}
        />
      </CardHeader>
      <CardContent className="flex flex-1 flex-col justify-between gap-2 pt-1">
        {!snap || !pts.length ? (
          <div className="grid h-[92px] place-items-center skel rounded-md ring-1 ring-line text-[10px] text-fg-dim">
            awaiting first settled lots…
          </div>
        ) : (
          <>
            <div className="flex items-baseline gap-2">
              <NumberTicker value={last} prefix="$" precision={2} plus className="text-xl" />
              {pts.length > 1 && (
                <span className={cn("num text-[11px]", d >= 0 ? "text-success" : "text-danger")}>
                  {d >= 0 ? "+" : ""}{d.toFixed(2)} / {win}
                </span>
              )}
            </div>
            <MiniArea points={pts} h={44} tone={last >= 0 ? "accent" : "danger"} />
          </>
        )}
        <div className="grid grid-cols-2 gap-2 border-t border-line pt-2">
          <div className="flex flex-col gap-0.5">
            <div className="text-[9px] uppercase tracking-wider text-fg-dim">
              books/s <span className="num text-fg-muted">{snap?.books_ps?.toFixed(1) ?? "—"}</span>
            </div>
            <MiniArea points={sliceRing(snap?.rings.pulse_books ?? [], win)} h={22} tone="info" />
          </div>
          <div className="flex flex-col gap-0.5">
            <div className="text-[9px] uppercase tracking-wider text-fg-dim">
              prints/min <span className="num text-fg-muted">{snap?.trades_pm?.toFixed(1) ?? "—"}</span>
            </div>
            <MiniArea points={sliceRing(snap?.rings.pulse_trades ?? [], win)} h={22} tone="neutral" />
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

/* ---------- Band 3 · Work queue ---------- */

function WorkQueue({ snap }: { snap: Snapshot | null }) {
  const [tab, setTab] = React.useState<"POS" | "MARKETS" | "LOTS">("POS");
  const rows = snap?.positions ?? [];
  const mkts = snap?.markets ?? [];
  const lots = (snap?.lots ?? []) as LotRow[];
  return (
    <Card>
      <CardHeader className="flex-row items-center justify-between space-y-0 gap-3">
        <div>
          <CardTitle>
            {tab === "POS" ? "Event exposure" : tab === "MARKETS" ? "Market mids" : "Open lots — strike grain"}
          </CardTitle>
          <CardDescription>
            {tab === "POS"
              ? `${rows.length} city-date events live · sorted by lock$ · PIN = a tier sits at its event ceiling`
              : tab === "MARKETS"
                ? `${mkts.length} by print activity · Δmid vs ~5m ago`
                : `${lots.length} strike markets holding open lots · L=cash-long S=short-margined · avg entry 0..1 · per band SWEEP|PROPT`}
          </CardDescription>
        </div>
        <AnimatedSegmented
          size="xs"
          value={tab}
          onChange={setTab as never}
          options={[
            { value: "POS", label: <Layers className="size-3" /> },
            { value: "MARKETS", label: <Database className="size-3" /> },
            { value: "LOTS", label: <Layers3 className="size-3" /> },
          ]}
        />
      </CardHeader>
      <CardContent className="pt-0">
        {!snap ? (
          <div className="grid gap-2 py-3">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="h-5 rounded skel" />
            ))}
          </div>
        ) : tab === "POS" ? (
          <Table>
            <THead>
              <Tr>
                <Th>Event · City</Th>
                <Th>T600</Th>
                <Th>T1000</Th>
                <Th>T2500</Th>
                <Th className="text-right">Lock$</Th>
                <Th className="text-right">WC$</Th>
                <Th>State</Th>
              </Tr>
            </THead>
            <TBody>
              {rows.map((r: EventRow) => (
                <Tr key={r.ev}>
                  <Td className="max-w-[220px]">
                    <div className="num text-[11px]">{r.ev}</div>
                    <div className="text-[9px] uppercase tracking-wide text-fg-dim">{r.city}</div>
                  </Td>
                  {TIERS.map((t) => (
                    <Td key={t} className="w-[88px]">
                      <div className="flex items-center gap-1.5">
                        <span className="num w-8 text-[11px]">{r.q[t].toFixed(0)}</span>
                        <div className="relative h-[4px] w-full max-w-[54px] overflow-hidden rounded-full bg-raised ring-1 ring-inset ring-line">
                          <div
                            className="absolute inset-y-0 left-0 rounded-full bg-white/45"
                            style={{
                              width: `${Math.min(100, r.q[t] / ({ T600: 10, T1000: 40, T2500: 80 }[t]) * 100)}%`,
                              transition: "width .6s cubic-bezier(.16,1,.3,1)",
                            }}
                          />
                        </div>
                      </div>
                    </Td>
                  ))}
                  <Td className="text-right num font-semibold">${r.lock.toFixed(0)}</Td>
                  <Td className="text-right num text-fg-muted">${(r.worst ?? 0).toFixed(0)}</Td>
                  <Td>
                    <Badge variant={r.pinned ? "warning" : "success"}>
                      {r.pinned ? "PIN" : "RUNNING"}
                    </Badge>
                  </Td>
                </Tr>
              ))}
            </TBody>
          </Table>
        ) : tab === "LOTS" ? (
          <Table>
            <THead>
              <Tr>
                <Th>Strike market · Event</Th>
                <Th>SWEEP&nbsp;L (avg)</Th>
                <Th>SWEEP&nbsp;S (avg)</Th>
                <Th>PROPT&nbsp;L (avg)</Th>
                <Th>PROPT&nbsp;S (avg)</Th>
                <Th className="text-right">Committed $</Th>
                <Th className="text-right">Lots</Th>
              </Tr>
            </THead>
            <TBody>
              {lots.map((l) => (
                <Tr key={l.tk}>
                  <Td className="max-w-[220px]">
                    <div className="num text-[11px]">{l.tk}</div>
                    <div className="text-[9px] uppercase tracking-wide text-fg-dim">{l.ev}</div>
                  </Td>
                  {([["sqLq", "avgLq"], ["sqSq", "avgSq"], ["ptLq", "avgLq"], ["ptSq", "avgSq"]] as const).map(
                    ([qk, ak], i) => (
                      <Td key={qk} className={cn("num", i % 2 === 0 ? "" : "")}>
                        <span className="font-semibold">{(l[qk] as number).toFixed(1)}</span>{" "}
                        <span className="text-[9.5px] text-fg-dim">@{(100 * (l[ak] as number)).toFixed(1)}¢</span>
                      </Td>
                    ),
                  )}
                  <Td className="text-right num font-semibold">${l.lock.toFixed(2)}</Td>
                  <Td className="text-right num text-fg-muted">{l.n}</Td>
                </Tr>
              ))}
            </TBody>
          </Table>
        ) : (
          <Table>
            <THead>
              <Tr>
                <Th>Market</Th>
                <Th>Bid / Ask</Th>
                <Th>Mid</Th>
                <Th>Δ5m</Th>
                <Th>Hit-share</Th>
                <Th>Age</Th>
                <Th className="text-right">Pr/min</Th>
              </Tr>
            </THead>
            <TBody>
              {mkts.map((m: MarketRow) => (
                <Tr key={m.tk}>
                  <Td className="max-w-[200px] num text-[11px]">{m.tk}</Td>
                  <Td className="num">{fmtBA(m.bb)} / {fmtBA(m.ba)}</Td>
                  <Td className="num font-semibold">{(m.mid * 100).toFixed(1)}¢</Td>
                  <Td
                    className={cn(
                      "num",
                      m.d_mid_5m == null ? "text-fg-dim" : m.d_mid_5m >= 0 ? "text-success" : "text-danger",
                    )}
                  >
                    {m.d_mid_5m == null ? "—" : `${(m.d_mid_5m * 100) >= 0 ? "+" : ""}${(m.d_mid_5m * 100).toFixed(1)}¢`}
                  </Td>
                  <Td><HitShare share={m.hit_share} /></Td>
                  <Td className="num text-fg-muted">{m.age_s.toFixed(0)}s</Td>
                  <Td className="text-right num">
                    {m.prints60}<span className="text-fg-dim">/{m.on60}</span>
                  </Td>
                </Tr>
              ))}
            </TBody>
          </Table>
        )}
      </CardContent>
      <CardFooter>
        <span className="inline-flex items-center gap-1.5">
          <Cpu className="size-3" /> derived only from engine tapes (books/trades/decisions/fills) — every number
          recomputable offline at any time
        </span>
      </CardFooter>
    </Card>
  );
}

/* ---------- Bottom persistent status bar (OpenSea pattern) ---------- */

function BottomBar({ snap, age }: { snap: Snapshot | null; age: number }) {
  const [nowS, setNowS] = React.useState(Date.now() / 1000);
  React.useEffect(() => {
    const t = setInterval(() => setNowS(Date.now() / 1000), 1000);
    return () => clearInterval(t);
  }, []);
  // next 13:30 UTC
  const nextEvFetch = (() => {
    const d = new Date();
    d.setUTCHours(13, 30, 0, 0);
    if (d.getTime() / 1000 <= nowS) d.setUTCDate(d.getUTCDate() + 1);
    return d;
  })();
  const secsTo = Math.max(0, nextEvFetch.getTime() / 1000 - nowS);
  const hh = String(Math.floor(secsTo / 3600)).padStart(2, "0");
  const mm = String(Math.floor((secsTo % 3600) / 60)).padStart(2, "0");
  const ss = String(Math.floor(secsTo % 60)).padStart(2, "0");
  const uptime = snap ? (snap.t - LAUNCH_T) / 3600 : 0;
  return (
    <div className="sticky bottom-0 z-40 flex flex-wrap items-center gap-x-4 gap-y-1 border-t border-line bg-background/90 px-4 py-1.5 text-[10.5px] text-fg-muted backdrop-blur-md">
      <span className="inline-flex items-center gap-1.5">
        <StateDot tone={age <= 15 ? "live" : "err"} />
        <code>kalshiP-paper</code>
        <span className="num">{age <= 15 ? `hb ${age}s` : `STALE ${age}s`}</span>
      </span>
      <span className="hidden sm:inline-flex">
        cyc <span className="num text-foreground">{snap?.cyc.toLocaleString() ?? "—"}</span>
        {" · "}err <span className="num">{snap?.err ?? "—"}</span>
      </span>
      <span>
        books/s <span className="num text-foreground">{snap?.books_ps.toFixed(1) ?? "—"}</span>
      </span>
      <span>
        prints/min <span className="num text-foreground">{snap?.trades_pm.toFixed(1) ?? "—"}</span>
      </span>
      <span>
        uptime <span className="num text-foreground">{uptime.toFixed(1)}h</span>
      </span>
      <span className="hidden md:inline-flex">
        next EV fetch <span className="num text-info">{hh}:{mm}:{ss}</span>
      </span>
      <span className="ml-auto inline-flex items-center gap-2">
        DECIDING SIGNAL: <Badge variant="accent" className="py-0"><b>P1–P6 @ Dec 27 ≥14:00 UTC</b></Badge>
      </span>
    </div>
  );
}
const LAUNCH_T = 1795811516; // 2026-11-27 13:51:56 UTC (engine start)

/* ---------- App composition ---------- */

export default function App() {
  const { snap, age } = useSnapshot("/snapshot.json", 4000);
  const [basis, setBasis] = React.useState<"SETTLE" | "MID">("SETTLE");
  return (
    <div className="min-h-screen">
      <ContextBar snap={snap} age={age} />

      {/* KPI band */}
      <div className="mx-auto grid max-w-[1400px] grid-cols-1 gap-2 p-3 px-4 md:grid-cols-2 xl:grid-cols-4">
        <KpiBand snap={snap} basis={basis} />
      </div>

      {/* narrative + charts band */}
      <div className="mx-auto grid max-w-[1400px] grid-cols-1 gap-2 px-4 pb-3 lg:grid-cols-2">
        <CapitalBaseCard snap={snap} />
        <div className="flex flex-col gap-2">
          <EquityCard snap={snap} win="1H" />
          <div className="hidden xl:flex h-fit">
            <div className="flex w-full items-center justify-between rounded-[var(--radius)] bg-surface px-4 py-2.5 ring-1 ring-line">
              <span className="text-[11px] text-fg-muted">
                P&L display basis — frozen verdict always uses SETTLE regardless
              </span>
              <AnimatedSegmented
                size="xs"
                value={basis}
                onChange={setBasis as never}
                options={[
                  { value: "SETTLE", label: "SETTLE" },
                  { value: "MID", label: "MID-NOW" },
                ]}
              />
            </div>
          </div>
        </div>
      </div>

      {/* work queue band */}
      <div className="mx-auto max-w-[1400px] px-4 pb-3">
        <WorkQueue snap={snap} />
      </div>

      <BottomBar snap={snap} age={age} />
    </div>
  );
}
