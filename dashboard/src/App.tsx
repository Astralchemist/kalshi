import * as React from "react";
import { useSnapshot } from "@/hooks/useSnapshot";
import { AnimatedSegmented } from "@/components/kokonutui/animated-segmented";
import { Badge, StateDot } from "@/components/ui/badge";
import { Sidebar, type View } from "@/components/shell/Sidebar";
import { TIERS, type Snapshot, type TierId } from "@/lib/types";
import { windowClock, dayLabel } from "@/components/lp2";
import { Overview } from "@/views/Overview";
import { TierView } from "@/views/TierView";
import { MobileHero } from "@/views/MobileHero";
import { Timer, Zap } from "lucide-react";

const readHash = (): View => {
  const h = window.location.hash.replace("#", "");
  return (TIERS as string[]).includes(h) ? (h as TierId) : "OVERVIEW";
};

function ContextBar({ snap, age, view, setView, study, setStudy }: { snap: Snapshot | null; age: number; view: View; setView: (v: View) => void; study: "LP3" | "LP4"; setStudy: (s: "LP3" | "LP4") => void }) {
  const live = age <= 15;
  const wc = snap ? windowClock(snap) : null;
  return (
    <div className="sticky top-0 z-40 flex flex-wrap items-center gap-2 border-b border-line bg-background/85 px-4 py-2.5 backdrop-blur-md">
      <div className="flex items-center gap-2 md:hidden">
        <span className="grid size-6 place-items-center rounded-md bg-accent-dim ring-1 ring-accent/30"><Zap className="size-3.5 text-accent" /></span>
        <span className="text-[13px] font-semibold heading tracking-tight">{study} · Desk</span>
      </div>
      <div className="hidden items-center gap-2 md:flex">
        <span className="text-[13px] font-semibold heading tracking-tight">{view === "OVERVIEW" ? "Overview" : `Account ${view}`}</span>
        <span className="text-[11px] text-fg-dim">
          {view === "OVERVIEW" ? (study === "LP3" ? "wedge · long YES above the max · hold to settle" : "ladder-set · rest the whole partition · direction-agnostic") : `$${snap?.tiers[view].deposit ?? "—"} deposit · frozen-criteria progress`}
        </span>
      </div>
      <div className="flex items-center gap-1">
        <AnimatedSegmented size="xs" value={study} onChange={(v) => setStudy(v as "LP3" | "LP4")}
          options={[{ value: "LP3", label: "LP3 wedge" }, { value: "LP4", label: "LP4 set" }]} />
      </div>
      <div className="order-last w-full md:hidden">
        <AnimatedSegmented
          size="xs"
          value={view}
          onChange={setView as never}
          options={[{ value: "OVERVIEW", label: "ALL" }, ...TIERS.map((t) => ({ value: t, label: t }))]}
        />
      </div>
      <div className="ml-auto flex flex-wrap items-center gap-1.5 text-[11px]">
        <Badge variant="accent">{snap ? `${snap.study} · WINDOW ${snap.window} · ${snap.mode}` : study}</Badge>
        {wc && snap && (
          <Badge variant="info">
            <Timer className="size-3" /> day <span className="num font-semibold">{wc.day}/7</span>
            <span className="num text-fg-muted">· closes {dayLabel(snap.win_to)}</span>
          </Badge>
        )}
        {snap?.engine.killed && <Badge variant="warning">kill-switch</Badge>}
        <Badge variant={live ? "success" : "danger"} className="gap-1.5">
          <StateDot tone={live ? "live" : "err"} />
          <span className="num">{live ? `${age}s ago` : `stale ${age}s`}</span>
        </Badge>
      </div>
    </div>
  );
}

export default function App() {
  const [study, setStudy] = React.useState<"LP3" | "LP4">(() =>
    (window.location.search.includes("lp4") ? "LP4" : "LP3"));
  const { snap, age, err } = useSnapshot(`/snapshot_${study.toLowerCase()}.json`);
  const [view, setViewRaw] = React.useState<View>(readHash);
  const setView = React.useCallback((v: View) => {
    setViewRaw(v);
    window.location.hash = v === "OVERVIEW" ? "" : v;
    window.scrollTo({ top: 0 });
  }, []);
  React.useEffect(() => {
    const f = () => setViewRaw(readHash());
    window.addEventListener("hashchange", f);
    return () => window.removeEventListener("hashchange", f);
  }, []);
  const ok = snap && snap.v === 2;
  const [mobile, setMobile] = React.useState(() => window.matchMedia("(max-width: 767px)").matches);
  const [full, setFull] = React.useState(false);
  React.useEffect(() => {
    const mq = window.matchMedia("(max-width: 767px)");
    const f = () => setMobile(mq.matches);
    mq.addEventListener("change", f);
    return () => mq.removeEventListener("change", f);
  }, []);
  if (mobile && !full && ok) return <MobileHero snap={snap} age={age} onFull={() => setFull(true)} />;

  return (
    <div className="min-h-screen">
      <Sidebar snap={ok ? snap : null} age={age} view={view} setView={setView} />
      <main className="md:pl-[15.5rem]">
        <ContextBar snap={ok ? snap : null} age={age} view={view} setView={setView} study={study} setStudy={setStudy} />
        <div className="mx-auto flex max-w-[1680px] flex-col gap-3 p-3 md:p-4">
          {!ok ? (
            <div className="grid min-h-[50vh] place-items-center rounded-[var(--radius)] text-[12px] text-fg-dim ring-1 ring-line skel">
              {err ? `snapshot unavailable: ${err}` : snap ? "snapshot is stale — waiting for the generator" : `loading ${study} snapshot…`}
            </div>
          ) : view === "OVERVIEW" ? (
            <Overview snap={snap} open={setView} />
          ) : (
            <TierView snap={snap} t={view} />
          )}
          <footer className="px-1 pb-4 pt-2 text-[10px] leading-relaxed text-fg-dim">
            Telemetry only — zero real money. SETTLE basis: hold to settle, maker entry, no exit. The verdict is the single run of the frozen evaluator at window close (LP3: <span className="num">10-prereg/prereg_eval_lp3.py</span> · LP4: <span className="num">11-prereg/prereg_eval_lp4.py</span>).
          </footer>
        </div>
      </main>
    </div>
  );
}
