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
import type { Snapshot, TierId, EventRow, MarketRow, LotRow } from "@/lib/types";
import { cn } from "@/lib/utils";
import { TIERS, DEP, CAPS, CONC, fmtBA, sliceRing, HitShare, BandRow, LadderChips, InfoHint, AccountCard, SeriesLanes, LotsTable, ActivityFeed, NextUp, LAUNCH_T, isCapPinned, type Win } from "@/components/shared";
import { Sidebar, type View } from "@/components/shell/Sidebar";
import { AccountView } from "@/views/AccountView";
import { CoverageCard, PerformanceCard, VarianceCalculator } from "@/views/OverviewPanels";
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

/* ---------- Band 0 · Context bar ---------- */

function ContextBar({ snap, age, view, setView }: { snap: Snapshot | null; age: number; view: View; setView: (v: View) => void }) {
  const live = age <= 15;
  const days = snap?.days_to_verdict;
  return (
    <div className="sticky top-0 z-40 flex flex-wrap items-center gap-2 border-b border-line bg-background/85 px-4 py-2.5 backdrop-blur-md">
      <div className="flex items-center gap-2 md:hidden">
        <span className="grid size-6 place-items-center rounded-md bg-accent-dim ring-1 ring-accent/30">
          <Activity className="size-3.5 text-accent" />
        </span>
        <span className="text-[13px] font-semibold heading tracking-tight">LP1 · Live Paper Desk</span>
      </div>
      <div className="hidden items-center gap-2 md:flex">
        <span className="text-[13px] font-semibold heading tracking-tight">
          {view === "OVERVIEW" ? "Overview" : `Account ${view}`}
        </span>
        <span className="text-[11px] text-fg-dim">
          {view === "OVERVIEW" ? "three independent accounts · one engine" : `$${DEP[view]} deposit · frozen-criteria progress`}
        </span>
      </div>
      {/* mobile view switcher (sidebar is md+) */}
      <div className="order-last w-full md:hidden">
        <AnimatedSegmented
          size="xs"
          value={view}
          onChange={setView as never}
          options={[{ value: "OVERVIEW", label: "ALL" }, ...TIERS.map((t) => ({ value: t, label: t }))]}
        />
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

function KpiBand({ snap, setView }: { snap: Snapshot | null; setView: (v: View) => void }) {
  if (!snap) return <SkeletonKpis />;
  const onRate = snap.on_rate_1h;
  return (
    <>
      {TIERS.map((t) => (
        <AccountCard key={t} tier={t} snap={snap} onOpen={() => setView(t)} />
      ))}
      {/* gate health: the one engine-wide metric — slim strip below 2xl, a card at 2xl */}
      <div className="flex flex-wrap items-center gap-x-5 gap-y-2 rounded-[var(--radius)] bg-surface px-4 py-3 ring-1 ring-line sm:col-span-3 2xl:col-span-1 2xl:flex-col 2xl:items-start 2xl:justify-between">
        <span className="flex items-center gap-2">
          <span className={cn("grid size-7 place-items-center rounded-md ring-1 [&_svg]:size-3.5", onRate > 0.25 && onRate < 0.75 ? "bg-success-dim ring-success/25 text-success" : "bg-warning-dim ring-warning/25 text-warning")}>
            <ShieldCheck />
          </span>
          <span className="text-[10px] font-medium uppercase tracking-wider text-fg-dim">Gate health · engine</span>
        </span>
        <NumberTicker value={onRate * 100} suffix="%" precision={1} className="text-xl font-semibold" />
        <div className="flex min-w-[180px] flex-1 flex-col gap-1 2xl:w-full">
          <div className="relative h-1.5 rounded-full bg-raised ring-1 ring-inset ring-line">
            <div className="absolute inset-y-0 rounded-full bg-success/25" style={{ left: "25%", width: "50%" }} />
            <div className="absolute top-1/2 size-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-foreground ring-2 ring-surface" style={{ left: `${Math.min(100, onRate * 100)}%` }} />
          </div>
          <div className="num flex justify-between text-[9px] text-fg-dim"><span>0%</span><span>P6 guard 25–75%</span><span>100%</span></div>
        </div>
        <span className="text-[10.5px] text-fg-muted">
          prints <span className="num">{snap.on_total_dec.toLocaleString()}</span> · OFF chase <span className="num">{snap.off_chase_1h}</span> / thin{" "}
          <span className="num">{snap.off_thin_1h}</span> · shared by all accounts
        </span>
      </div>
    </>
  );
}

/* ---------- Band 2 · Narrative + charts ---------- */

/* Band-row inside a tier's anatomy: one bound-book (SWEEP | PROPT) */
function CapitalBaseCard({ snap }: { snap: Snapshot | null }) {
  if (!snap) return <div className="min-h-[320px] rounded-[var(--radius)] ring-1 ring-line skel" />;
  return (
    <Card className="flex flex-col dotgrid">
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <div>
          <CardTitle>Notional deposits — full grain</CardTitle>
          <CardDescription>
            exact venue economics: LONGS pay p·ct cash upfront; SHORTS post (1−p)·ct margin · one deposit backs both bound-books
          </CardDescription>
        </div>
        <Badge variant="outline">3 independent accounts</Badge>
      </CardHeader>
      <CardContent className="flex flex-1 flex-col gap-3.5 pt-1">
        {TIERS.map((t) => {
          const tr = snap.tiers[t];
          const an = tr.anatomy;
                  const freePct = 100 * an.free / tr.deposit;
          const lonPct = 100 * an.long_cash / tr.deposit;
          const shorPct = 100 * an.short_margin / tr.deposit;
          return (
            <div key={t} className="flex flex-col gap-1.5 border-b border-line pb-3 last:border-0 last:pb-0">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="text-[12px] font-semibold heading">{t}</span>
                  <Badge variant="outline" className="px-1.5 py-0 text-[9.5px] num">${tr.deposit}</Badge>
                  {isCapPinned(tr, t) && <Badge variant="warning" className="px-1.5 py-0 text-[9.5px]">CAP-PINNED</Badge>}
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
                  <span className={cn("font-medium", lonPct > 18 ? "text-background/90" : "text-accent")}>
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


function ActivityCard({ snap }: { snap: Snapshot | null }) {
  return (
    <Card className="flex flex-1 flex-col">
      <CardHeader>
        <CardTitle className="flex items-center gap-1.5"><Radio className="size-3.5 text-accent" /> Activity</CardTitle>
        <CardDescription>settle fetches · virtual-ladder trips · engine events</CardDescription>
      </CardHeader>
      <CardContent className="flex-1 pt-0">
        {snap ? (
          <div className="flex h-full flex-col justify-between gap-4">
            <ActivityFeed snap={snap} limit={6} />
            <div className="grid grid-cols-2 gap-3">
              {([["engine books/s", snap.books_ps, snap.rings.pulse_books, "info"], ["engine prints/min", snap.trades_pm, snap.rings.pulse_trades, "neutral"]] as const).map(([l, v, pts, t]) => (
                <div key={l} className="flex flex-col gap-1">
                  <div className="text-[9.5px] uppercase tracking-wider text-fg-dim">{l} <span className="num text-fg-muted">{v.toFixed(1)}</span></div>
                  <MiniArea points={sliceRing(pts, "6H")} h={40} tone={t} />
                </div>
              ))}
            </div>
            <NextUp snap={snap} />
          </div>
        ) : <div className="h-24 skel rounded-md" />}
      </CardContent>
    </Card>
  );
}

/* ---------- Band 3 · Work queue ---------- */

function WorkQueue({ snap }: { snap: Snapshot | null }) {
  const [tab, setTab] = React.useState<"POS" | "MARKETS" | "LOTS">("POS");
  const [lotTier, setLotTier] = React.useState<TierId>("T600");
  const rows = snap?.positions ?? [];
  const mkts = snap?.markets ?? [];
  const lots = (snap?.lots_t?.[lotTier] ?? []) as LotRow[];
  return (
    <Card>
      <CardHeader className="flex-row items-center justify-between space-y-0 gap-3">
        <div>
          <CardTitle>
            {tab === "POS" ? "Event exposure" : tab === "MARKETS" ? "Market mids" : "Open lots — strike grain"}
          </CardTitle>
          <CardDescription>
            {tab === "POS"
              ? `${rows.length} city-date events live · per account: SWEEP ct vs event ceiling + exact committed $ (both bands)`
              : tab === "MARKETS"
                ? `${mkts.length} by print activity · Δmid vs ~5m ago`
                : `${lotTier} only · ${lots.length} strike markets · L=cash-long S=short-margined · avg entry · per band SWEEP|PROPT`}
          </CardDescription>
        </div>
        <div className="flex items-center gap-2">
        {tab === "LOTS" && (
          <AnimatedSegmented
            size="xs"
            value={lotTier}
            onChange={setLotTier as never}
            options={TIERS.map((t) => ({ value: t, label: t }))}
          />
        )}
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
        </div>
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
                    <Td key={t} className="w-[150px]">
                      <div className="flex items-center gap-1.5">
                        <span className={cn("num w-8 text-[11px]", r.q[t] >= CONC[t] * 0.999 && "text-warning")}>{r.q[t].toFixed(0)}</span>
                        <div className="relative h-[4px] w-full max-w-[54px] overflow-hidden rounded-full bg-raised ring-1 ring-inset ring-line">
                          <div
                            className={cn("absolute inset-y-0 left-0 rounded-full", r.q[t] >= CONC[t] * 0.999 ? "bg-warning" : "bg-white/45")}
                            style={{
                              width: `${Math.min(100, (r.q[t] / CONC[t]) * 100)}%`,
                              transition: "width .6s cubic-bezier(.16,1,.3,1)",
                            }}
                          />
                        </div>
                        <span className="num ml-auto text-[10.5px] font-semibold">${(r.lock_t?.[t] ?? 0).toFixed(2)}</span>
                      </div>
                    </Td>
                  ))}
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
          <LotsTable lots={lots} empty={`${lotTier} holds no open lots right now`} />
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

/* ---------- App composition ---------- */

const VIEWS: View[] = ["OVERVIEW", ...TIERS];
function viewFromHash(): View {
  const h = window.location.hash.replace("#", "").toUpperCase();
  return (VIEWS as string[]).includes(h) ? (h as View) : "OVERVIEW";
}
/** view lives in the URL hash so a tunnel link can deep-link straight to an account */
function useHashView(): [View, (v: View) => void] {
  const [view, setViewState] = React.useState<View>(viewFromHash);
  React.useEffect(() => {
    const on = () => setViewState(viewFromHash());
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  const setView = React.useCallback((v: View) => {
    window.location.hash = v === "OVERVIEW" ? "" : v;
    setViewState(v);
    window.scrollTo({ top: 0 });
  }, []);
  return [view, setView];
}

function OverviewView({ snap, setView }: { snap: Snapshot | null; setView: (v: View) => void }) {
  return (
    <>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 2xl:grid-cols-[1fr_1fr_1fr_0.85fr]">
        <KpiBand snap={snap} setView={setView} />
      </div>
      <div className="grid grid-cols-1 gap-3 xl:grid-cols-3">
        <div className="xl:col-span-2"><PerformanceCard snap={snap} /></div>
        <ActivityCard snap={snap} />
      </div>
      <CoverageCard snap={snap} />
      <div className="grid grid-cols-1 gap-3 2xl:grid-cols-2">
        <CapitalBaseCard snap={snap} />
        <VarianceCalculator snap={snap} />
      </div>
      <WorkQueue snap={snap} />
    </>
  );
}

export default function App() {
  const { snap, age } = useSnapshot("/snapshot.json", 4000);
  const [view, setView] = useHashView();
  return (
    <div className="min-h-screen">
      <Sidebar snap={snap} age={age} view={view} setView={setView} />
      <div className="flex min-h-screen flex-col md:pl-[16.5rem]">
        <ContextBar snap={snap} age={age} view={view} setView={setView} />
        <main key={view} className="mx-auto flex w-full max-w-[2400px] flex-1 flex-col gap-3 p-4 lg:px-5">
          {view === "OVERVIEW" ? <OverviewView snap={snap} setView={setView} /> : <AccountView snap={snap} tier={view} />}
        </main>
        <BottomBar snap={snap} age={age} />
      </div>
    </div>
  );
}
