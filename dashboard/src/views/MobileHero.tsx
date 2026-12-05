import * as React from "react";
import { cn } from "@/lib/utils";
import { MiniArea } from "@/components/charts/mini-area";
import { TIERS, type Snapshot, type TierId } from "@/lib/types";
import { TIER_COLOR, usd, tone } from "@/components/lp2";
import { ChevronDown, LayoutGrid } from "lucide-react";

/* Mobile desk: one huge cumulative number. Tap -> flow curves from the total into the four
   accounts (stroke width ∝ volume), each with realized net, volume, risk right now, last exit Ns ago. */

const ago = (s: number | null) => {
  if (s == null) return "no exits yet";
  const v = Math.max(0, Math.round(s));
  return v < 120 ? `${v}s ago` : v < 7200 ? `${Math.round(v / 60)}m ago` : `${(v / 3600).toFixed(1)}h ago`;
};

function FlowCurves({ snap, w = 360, h = 120 }: { snap: Snapshot; w?: number; h?: number }) {
  const vols = TIERS.map((t) => snap.tiers[t].vol_ct);
  const vmax = Math.max(1, ...vols);
  const x0 = w / 2;
  const slot = w / TIERS.length;
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="block w-full" style={{ height: h }} aria-hidden>
      {TIERS.map((t, i) => {
        const x1 = slot * i + slot / 2;
        const sw = 2 + 12 * Math.sqrt(vols[i] / vmax);
        const d = `M ${x0} 0 C ${x0} ${h * 0.55}, ${x1} ${h * 0.45}, ${x1} ${h}`;
        return (
          <g key={t}>
            <path d={d} fill="none" stroke={TIER_COLOR[t]} strokeOpacity={0.18} strokeWidth={sw} strokeLinecap="round" />
            <path d={d} fill="none" stroke={TIER_COLOR[t]} strokeWidth={1.4} strokeDasharray="3 7" className="flow-dash" />
          </g>
        );
      })}
      <circle cx={x0} cy={2} r={3} className="fill-foreground" />
    </svg>
  );
}

function AccountTile({ snap, t, age }: { snap: Snapshot; t: TierId; age: number }) {
  const ts = snap.tiers[t];
  const net = ts.arms.CROSS30.net;
  const since = ts.last_exit_t == null ? null : snap.t - ts.last_exit_t + age;
  return (
    <div className="relative flex flex-col gap-2 overflow-hidden rounded-2xl bg-surface p-3 ring-1 ring-line">
      <span aria-hidden className="absolute inset-x-0 top-0 h-[2px]" style={{ background: TIER_COLOR[t] }} />
      <div className="flex items-center justify-between">
        <span className="flex items-center gap-1.5 text-[12px] font-semibold">
          <span className="size-2 rounded-full" style={{ background: TIER_COLOR[t] }} />{t}
        </span>
        <span className="num text-[10px] text-fg-dim">${ts.deposit.toLocaleString()}</span>
      </div>
      <div className={cn("num text-[22px] font-semibold leading-none", tone(net))}>{usd(net)}</div>
      <MiniArea points={ts.equity.CROSS30} h={30} tone={net >= 0 ? "accent" : "danger"} />
      <div className="grid grid-cols-2 gap-x-2 gap-y-1.5 text-[10.5px]">
        <span className="text-fg-dim">volume</span>
        <span className="num text-right">{ts.vol_ct.toLocaleString(undefined, { maximumFractionDigits: 0 })} ct</span>
        <span className="text-fg-dim">at risk now</span>
        <span className="num text-right font-semibold text-warning">${ts.risk.now.toFixed(2)}</span>
        <span className="text-fg-dim">of deposit</span>
        <span className="num text-right text-fg-muted">{(ts.risk.pct * 100).toFixed(2)}%</span>
        <span className="text-fg-dim">open lots</span>
        <span className="num text-right text-fg-muted">{ts.risk.lots} · {ts.risk.ct.toFixed(1)} ct</span>
        <span className="text-fg-dim">last exit</span>
        <span className="num text-right text-fg-muted">{ago(since)}</span>
      </div>
    </div>
  );
}

export function MobileHero({ snap, age, onFull }: { snap: Snapshot; age: number; onFull: () => void }) {
  const [open, setOpen] = React.useState(() => window.location.hash === "#flow");
  const total = TIERS.reduce((a, t) => a + snap.tiers[t].arms.CROSS30.net, 0);
  const risk = TIERS.reduce((a, t) => a + snap.tiers[t].risk.now, 0);
  const live = age <= 15;
  return (
    <div className="flex min-h-[100svh] flex-col px-4 pb-6 pt-[max(env(safe-area-inset-top),16px)]">
      <div className="flex items-center justify-between text-[10.5px] text-fg-dim">
        <span>LP2 · window A · paper</span>
        <span className={cn("num flex items-center gap-1.5", live ? "text-fg-muted" : "text-danger")}>
          <span className={cn("size-1.5 rounded-full", live ? "bg-success pulse" : "bg-danger")} />
          {live ? `${age}s ago` : `stale ${age}s`}
        </span>
      </div>

      <button
        onClick={() => setOpen((o) => !o)}
        className={cn("flex flex-col items-center justify-center gap-2 text-center transition-[padding] duration-500", open ? "pt-8 pb-1" : "flex-1")}
        aria-expanded={open}
      >
        <span className="text-[10px] font-medium uppercase tracking-[0.18em] text-fg-dim">cumulative realized</span>
        <span className={cn("num whitespace-nowrap font-semibold leading-none tracking-tighter transition-[font-size] duration-500", tone(total), open ? "text-[56px]" : "text-[clamp(52px,18vw,120px)]")}>
          {total < 0 ? "−" : "+"}${Math.abs(total).toFixed(2)}
        </span>
        <span className="num text-[11px] text-fg-muted">
          4 accounts · <span className="text-warning">${risk.toFixed(2)} at risk now</span>
        </span>
        <ChevronDown className={cn("mt-1 size-4 text-fg-dim transition-transform", open && "rotate-180")} />
      </button>

      {open && (
        <div className="fade-in flex flex-col gap-0">
          <FlowCurves snap={snap} />
          <div className="grid grid-cols-2 gap-2.5">
            {TIERS.map((t) => <AccountTile key={t} snap={snap} t={t} age={age} />)}
          </div>
          <p className="mt-3 text-center text-[9.5px] leading-relaxed text-fg-dim">
            realized = 30s crossed exits net of taker fees · risk = max loss of lots open right now · curve width ∝ volume
          </p>
          <button onClick={onFull} className="mx-auto mt-3 flex items-center gap-1.5 rounded-full px-3 py-1.5 text-[11px] text-fg-muted ring-1 ring-line">
            <LayoutGrid className="size-3" /> full desk
          </button>
        </div>
      )}
    </div>
  );
}
