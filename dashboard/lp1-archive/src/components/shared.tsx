import * as React from "react";
import { cn } from "@/lib/utils";
import { Badge, StateDot } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Tooltip, TooltipTrigger, TooltipContent } from "@/components/ui/tooltip";
import { Table, THead, Th, Tr, TBody, Td } from "@/components/ui/table";
import { MiniArea } from "@/components/charts/mini-area";
import { NumberTicker } from "@/components/kokonutui/number-ticker";
import { Radio } from "lucide-react";
import type { LadderRung, LotRow, ModelLedger, Point, Snapshot, TierId, TierState } from "@/lib/types";

export const TIERS: TierId[] = ["T600", "T1000", "T2500"];
export const DEP: Record<TierId, number> = { T600: 600, T1000: 1000, T2500: 2500 };
export const CAPS: Record<TierId, number> = { T600: 80, T1000: 400, T2500: 1000 };
export const CONC: Record<TierId, number> = { T600: 10, T1000: 40, T2500: 80 };

/** account identity colours (CSS vars → work in SVG strokes too) */
export const ACCT_COLOR: Record<TierId, string> = {
  T600: "var(--color-t600)",
  T1000: "var(--color-t1000)",
  T2500: "var(--color-t2500)",
};
export const AcctDot = ({ tier, className }: { tier: TierId; className?: string }) => (
  <span className={cn("inline-block size-2 shrink-0 rounded-full", className)} style={{ background: ACCT_COLOR[tier] }} />
);
export const totalPnl = (tr: TierState) => tr.realized_settle + (tr.unreal ?? 0);

export const fmtBA = (v: number | null) => (v == null ? "—" : `${(v * 100).toFixed(0)}¢`);
export const hoursOf: Record<"1H" | "6H" | "ALL", number> = { "1H": 1, "6H": 6, ALL: 720 };
export function sliceRing<T extends { t: number }>(ring: T[], win: keyof typeof hoursOf): T[] {
  if (!ring.length) return [];
  const cut = Date.now() / 1000 - hoursOf[win] * 3600;
  const s = ring.filter((p) => p.t >= cut);
  return s.length > 1 ? s : [s[0], ring.at(-1)!];
}

export const InfoHint = () => (
  <span className="grid size-3.5 place-items-center rounded-full bg-raised ring-1 ring-line text-[8px] font-semibold text-fg-dim">
    i
  </span>
);

export function HitShare({ share }: { share: number }) {
  return (
    <div className="flex items-center gap-1.5">
      <span className={cn("num text-[11px]", share > 0.7 ? "text-warning" : "")}>
        {(share * 100).toFixed(0)}%
      </span>
      <div className="relative h-[5px] w-10 overflow-hidden rounded-full bg-raised ring-1 ring-inset ring-line">
        <div
          className="absolute inset-y-0 left-0 rounded-full bg-accent"
          style={{ width: `${Math.min(100, share * 100)}%`, transition: "width .6s cubic-bezier(.16,1,.3,1)" }}
        />
      </div>
    </div>
  );
}

export function LadderChips({ rungs }: { rungs?: Record<"day" | "week" | "month", LadderRung> }) {
  if (!rungs) return null;
  const label = { day: "D", week: "W", month: "M" } as const;
  return (
    <div className="flex flex-wrap gap-1">
      {(["day", "week", "month"] as const).map((k) => {
        const r = rungs[k];
        return (
          <Tooltip key={k}>
            <TooltipTrigger asChild>
              <span
                className={cn(
                  "inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[9.5px] num ring-1",
                  r.tripped
                    ? "bg-danger-dim text-danger ring-danger/30"
                    : r.used > 0.6
                      ? "bg-warning-dim text-warning ring-warning/25"
                      : "bg-raised text-fg-dim ring-line",
                )}
              >
                {label[k]}<span className="font-semibold">${Math.abs(r.thr).toFixed(0)}</span>
                <span className={r.val < 0 ? "text-danger" : "text-fg-muted"}>
                  {r.val >= 0 ? "+" : ""}{r.val.toFixed(1)}
                </span>
              </span>
            </TooltipTrigger>
            <TooltipContent>
              virtual-ladder {k}: settle-basis ${r.val.toFixed(2)} vs threshold ${r.thr.toFixed(2)}
              ({Math.round(r.used * 100)}% of rung consumed{r.tripped ? ` · TRIPPED ×${r.trips}` : ""}).
              Paper mode never halts — trips are telemetry for sizing real halt rules.
            </TooltipContent>
          </Tooltip>
        );
      })}
    </div>
  );
}

export function BandRow({
  name,
  led,
  cap,
}: {
  name: "SWEEP" | "PROPT";
  led: ModelLedger;
  cap: number;
}) {
  const Lq = led.long_q ?? 0, Sq = led.short_q ?? 0, q = led.q_open;
  return (
    <div className="flex items-center gap-2 text-[10px]">
      <span className={cn("w-11 shrink-0 font-semibold", name === "SWEEP" ? "text-accent" : "text-info")}>
        {name}
      </span>
      <div className="flex min-w-0 flex-1 items-center gap-1.5">
        <div title={`LONG ${Lq.toFixed(1)}ct · cash paid`} className="w-[40%]">
          <Progress value={q ? (Lq / Math.max(q, 0.01)) * 100 : 0} tone="default" instant className="h-[4px]" />
          <span className="num block pt-0.5 leading-none text-fg-dim">L {Lq.toFixed(1)}</span>
        </div>
        <div title={`SHORT ${Sq.toFixed(1)}ct · margin posted`} className="w-[40%]">
          <Progress value={q ? (Sq / Math.max(q, 0.01)) * 100 : 0} tone="warn" instant className="h-[4px]" />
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

/** Status chip used by proof rows */
export type ProofStatus = "TOO-EARLY" | "ON-TRACK" | "AT-RISK" | "WOULD-PASS" | "WOULD-FAIL";
export function StatusChip({ status }: { status: ProofStatus }) {
  const map: Record<ProofStatus, string> = {
    "TOO-EARLY": "bg-raised text-fg-dim ring-line",
    "ON-TRACK": "bg-info-dim text-info ring-info/25",
    "AT-RISK": "bg-warning-dim text-warning ring-warning/25",
    "WOULD-PASS": "bg-success-dim text-success ring-success/25",
    "WOULD-FAIL": "bg-danger-dim text-danger ring-danger/25",
  };
  return (
    <span className={cn("inline-flex items-center rounded px-1.5 py-0.5 text-[9px] font-bold tracking-widest", map[status])}>
      {status}
    </span>
  );
}

/* ---------- per-account building blocks (never pooled) ---------- */

export type Win = keyof typeof hoursOf;

/** true when either bound-book of this account sits at its contract cap */
export const isCapPinned = (tr: TierState, tier: TierId) =>
  (["SWEEP", "PROPT"] as const).some((m) => tr.ledgers[m].q_open >= CAPS[tier] * 0.999);

export const fillAdmit = (tr: TierState) =>
  tr.fills_tot + tr.misses > 0 ? tr.fills_tot / (tr.fills_tot + tr.misses) : 0;

const signed = (v: number, p = 2) => `${v >= 0 ? "+" : "−"}$${Math.abs(v).toFixed(p)}`;

/** compact account card — one per tier, clickable into its account view */
export function AccountCard({
  tier,
  snap,
  onOpen,
}: {
  tier: TierId;
  snap: Snapshot;
  onOpen?: () => void;
}) {
  const tr = snap.tiers[tier];
  const an = tr.anatomy;
  const util = (100 * an.committed) / DEP[tier];
  const capQ = CAPS[tier] * 2;
  const pinned = isCapPinned(tr, tier);
  return (
    <button
      onClick={onOpen}
      className="group relative flex flex-col gap-2.5 overflow-hidden rounded-[var(--radius)] bg-surface p-3.5 text-left ring-1 ring-line transition-colors hover:bg-hover hover:ring-line-2"
    >
      <span aria-hidden className="absolute inset-x-0 top-0 h-[2px]" style={{ background: ACCT_COLOR[tier] }} />
      <div className="flex items-center justify-between gap-2">
        <span className="flex items-center gap-1.5">
          <AcctDot tier={tier} />
          <span className="text-[13px] font-semibold heading">{tier}</span>
          <Badge variant="outline" className="num px-1.5 py-0 text-[9.5px]">${DEP[tier].toLocaleString()}</Badge>
          {pinned && <Badge variant="warning" className="px-1.5 py-0 text-[9px]">CAP-PINNED</Badge>}
        </span>
        <span className="text-[10px] text-fg-dim transition-colors group-hover:text-accent">open →</span>
      </div>
      <div className="flex items-baseline justify-between gap-2">
        <span className="flex items-baseline gap-1.5">
          <NumberTicker value={an.committed} prefix="$" precision={2} className="text-xl font-semibold" />
          <span className="num text-[10px] text-fg-dim">committed · {util.toFixed(1)}%</span>
        </span>
        <span className="flex flex-col items-end leading-tight">
          <span className={cn("num text-[12px] font-semibold", totalPnl(tr) > 0 ? "text-success" : totalPnl(tr) < 0 ? "text-danger" : "text-fg-muted")}>
            {signed(totalPnl(tr))}
          </span>
          <span className="num text-[9px] text-fg-dim">real {signed(tr.realized_settle)} · unr {signed(tr.unreal ?? 0)}</span>
        </span>
      </div>
      <Progress value={util} tone={util > 60 ? "warn" : "default"} instant className="h-[4px]" />
      <LedgerDay tr={tr} tier={tier} compact />
      <div className="grid grid-cols-3 gap-2 border-t border-line pt-2 text-[9.5px] num text-fg-dim">
        <span>
          <b className="block text-[11px] text-foreground">{tr.open.toFixed(0)}<span className="font-normal text-fg-dim">/{capQ}</span></b>
          open ct
        </span>
        <span>
          <b className="block text-[11px] text-foreground">{tr.wl[0]}/{tr.wl[1]}</b>
          W/L settled
        </span>
        <span>
          <b className="block text-[11px] text-foreground">{(fillAdmit(tr) * 100).toFixed(0)}%</b>
          fills admitted
        </span>
      </div>
    </button>
  );
}

/** one account's settle-equity + committed$ lanes */
export function SeriesLanes({ tier, snap, win, compact }: { tier: TierId; snap: Snapshot; win: Win; compact?: boolean }) {
  const r = snap.rings_t?.[tier];
  const eq: Point[] = sliceRing(r?.equity ?? [], win);
  const lk: Point[] = sliceRing(r?.lock_hist ?? [], win);
  const tr = snap.tiers[tier];
  const last = tr.realized_settle;
  const d = eq.length > 1 ? last - eq[0].v : 0;
  return (
    <div className={cn("grid items-center gap-3", compact ? "grid-cols-[64px_1fr_1fr]" : "grid-cols-2")}>
      {compact && (
        <span className="flex flex-col">
          <span className="text-[12px] font-semibold heading">{tier}</span>
          <span className="num text-[9.5px] text-fg-dim">${DEP[tier].toLocaleString()}</span>
        </span>
      )}
      <div className="flex min-w-0 flex-col gap-1">
        <div className="flex items-baseline justify-between gap-2 text-[9.5px] uppercase tracking-wider text-fg-dim">
          <span>settle equity</span>
          <span className={cn("num normal-case tracking-normal", last > 0 ? "text-success" : last < 0 ? "text-danger" : "text-fg-muted")}>
            {signed(last)}{eq.length > 1 && <span className="text-fg-dim"> ({d >= 0 ? "+" : ""}{d.toFixed(2)}/{win})</span>}
          </span>
        </div>
        {eq.length ? <MiniArea points={eq} h={compact ? 30 : 48} tone={last >= 0 ? "accent" : "danger"} />
          : <div className="skel rounded" style={{ height: compact ? 30 : 48 }} />}
      </div>
      <div className="flex min-w-0 flex-col gap-1">
        <div className="flex items-baseline justify-between gap-2 text-[9.5px] uppercase tracking-wider text-fg-dim">
          <span>committed $</span>
          <span className="num normal-case tracking-normal text-fg-muted">${tr.lock.toFixed(2)}</span>
        </div>
        {lk.length ? <MiniArea points={lk} h={compact ? 30 : 48} tone="info" />
          : <div className="skel rounded" style={{ height: compact ? 30 : 48 }} />}
      </div>
    </div>
  );
}

export function LotsTable({ lots, empty = "no open lots" }: { lots: LotRow[]; empty?: string }) {
  if (!lots.length) return <div className="py-6 text-center text-[11px] text-fg-dim">{empty}</div>;
  return (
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
            {([["sqLq", "avgLq"], ["sqSq", "avgSq"], ["ptLq", "avgLq"], ["ptSq", "avgSq"]] as const).map(([qk, ak]) => (
              <Td key={qk} className="num">
                <span className={cn("font-semibold", !l[qk] && "text-fg-dim")}>{l[qk].toFixed(1)}</span>{" "}
                {l[qk] > 0 && <span className="text-[9.5px] text-fg-dim">@{(100 * l[ak]).toFixed(1)}¢</span>}
              </Td>
            ))}
            <Td className="text-right num font-semibold">${l.lock.toFixed(2)}</Td>
            <Td className="text-right num text-fg-muted">{l.n}</Td>
          </Tr>
        ))}
      </TBody>
    </Table>
  );
}

/** activity feed; with `tier`, keeps only that account's lines plus engine-wide ones */
export function ActivityFeed({ snap, tier, limit = 8 }: { snap: Snapshot; tier?: TierId; limit?: number }) {
  const items = snap.activity
    .filter((a) => !tier || !/\bT(600|1000|2500)\b/.test(a.msg) || new RegExp(`\\b${tier}\\b`).test(a.msg))
    .slice(-limit)
    .reverse();
  const tone = { EVF: "text-info", "HALT-VIRTUAL": "text-danger", ENGINE: "text-warning", SNAP: "text-fg-muted" } as const;
  return (
    <div className="flex flex-col">
      {items.length === 0 && (
        <div className="flex flex-col items-center gap-1 py-5 text-center text-[11px] text-fg-dim">
          <Radio className="size-4" />
          quiet — settle fetches land daily ~13:30 UTC; virtual-ladder trips also post here
        </div>
      )}
      {items.map((a, i) => (
        <div key={i} className="flex gap-2 border-b border-line py-1.5 text-[10.5px] last:border-0">
          <span className="num shrink-0 text-fg-dim">{new Date(a.t * 1000).toISOString().slice(5, 16).replace("T", " ")}</span>
          <b className={cn("shrink-0 font-semibold", tone[a.kind])}>{a.kind}</b>
          <span className="min-w-0 text-fg-muted">{a.msg}</span>
        </div>
      ))}
    </div>
  );
}

/* ---------- schedule / proof timeline ---------- */

export const LAUNCH_T = 1795787516;                                 // 2026-11-27 13:51:56 UTC engine start
export const EVAL_FROM_T = Date.UTC(2026, 11, 1) / 1000;           // P-window opens
export const XMAS_T = Date.UTC(2026, 11, 19) / 1000;               // XMASWK regime
export const VERDICT_T = Date.UTC(2026, 11, 27, 14) / 1000;        // frozen eval runs

export function nextSettleFetch(nowS: number) {
  const d = new Date(nowS * 1000);
  d.setUTCHours(13, 30, 0, 0);
  if (d.getTime() / 1000 <= nowS) d.setUTCDate(d.getUTCDate() + 1);
  return d.getTime() / 1000;
}
export function fmtIn(secs: number) {
  if (secs <= 0) return "now";
  const d = Math.floor(secs / 86400), h = Math.floor((secs % 86400) / 3600), m = Math.floor((secs % 3600) / 60);
  return d > 0 ? `${d}d ${h}h` : `${h}h ${String(m).padStart(2, "0")}m`;
}

/** what lands next — fills empty activity space with things that are actually pending */
export function NextUp({ snap, tier }: { snap: Snapshot; tier?: TierId }) {
  const now = snap.t;
  const tiers = tier ? [tier] : TIERS;
  return (
    <div className="flex flex-col gap-2">
      <div className="text-[9.5px] uppercase tracking-wider text-fg-dim">next up</div>
      <div className="grid grid-cols-2 gap-2">
        <div className="rounded-md bg-raised/70 px-2.5 py-2 ring-1 ring-line">
          <div className="text-[9.5px] text-fg-dim">settle fetch · 13:30 UTC</div>
          <div className="num text-[13px] font-semibold text-info">{fmtIn(nextSettleFetch(now) - now)}</div>
        </div>
        <div className="rounded-md bg-raised/70 px-2.5 py-2 ring-1 ring-line">
          <div className="text-[9.5px] text-fg-dim">{now < EVAL_FROM_T ? "P-window opens · Dec 01" : "verdict · Dec 27 14:00"}</div>
          <div className="num text-[13px] font-semibold text-accent">{fmtIn((now < EVAL_FROM_T ? EVAL_FROM_T : VERDICT_T) - now)}</div>
        </div>
      </div>
      <div className="flex flex-col">
        {tiers.map((t) => {
          const p = snap.tiers[t].pending;
          return (
            <div key={t} className="flex items-center justify-between border-b border-line py-1.5 text-[10.5px] last:border-0">
              <span className="text-fg-muted">
                {!tier && <b className="mr-1.5 font-semibold text-foreground">{t}</b>}
                lots awaiting settled results
              </span>
              <span className="num">
                <b>{(p?.n ?? 0).toLocaleString()}</b>
                <span className="text-fg-dim"> lots · {(p?.ct ?? 0).toLocaleString()} ct</span>
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

/** compact proof timeline: launch → P-window → XMASWK → verdict */
export function ProofTimeline({ now }: { now: number }) {
  const span = VERDICT_T - LAUNCH_T;
  const pos = (t: number) => Math.max(0, Math.min(100, ((t - LAUNCH_T) / span) * 100));
  const marks = [
    { t: LAUNCH_T, label: "Launch", d: "Nov 27" },
    { t: EVAL_FROM_T, label: "P-window", d: "Dec 01" },
    { t: XMAS_T, label: "Xmas wk", d: "Dec 19" },
    { t: VERDICT_T, label: "Verdict", d: "Dec 27" },
  ];
  const pct = pos(now);
  return (
    <div className="flex flex-col gap-2.5">
      <div className="relative h-1.5 rounded-full bg-raised ring-1 ring-inset ring-line">
        <div
          className="absolute inset-y-0 left-0 rounded-full bg-gradient-to-r from-accent/40 to-accent"
          style={{ width: `${pct}%`, transition: "width .6s cubic-bezier(.16,1,.3,1)" }}
        />
        {marks.map((m) => (
          <span
            key={m.label}
            className={cn("absolute top-1/2 size-2 -translate-x-1/2 -translate-y-1/2 rounded-full ring-2 ring-surface",
              now >= m.t ? "bg-accent" : "bg-line-2")}
            style={{ left: `${pos(m.t)}%` }}
          />
        ))}
      </div>
      <div className="flex flex-col gap-1">
        {marks.map((m) => {
          const done = now >= m.t;
          const next = !done && marks.every((x) => x.t >= m.t || now >= x.t) && marks.find((x) => now < x.t) === m;
          return (
            <div key={m.label} className="flex items-center justify-between text-[10px]">
              <span className={cn("flex items-center gap-1.5", done ? "text-fg-muted" : next ? "text-foreground" : "text-fg-dim")}>
                <span className={cn("size-1.5 rounded-full", done ? "bg-accent" : next ? "bg-info" : "bg-line-2")} />
                {m.label}
              </span>
              <span className={cn("num", next ? "text-info" : "text-fg-dim")}>{done ? m.d : `${m.d} · ${fmtIn(m.t - now)}`}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

/** contracts filled today (UTC) per ledger vs that ledger's open-contract cap */
export function LedgerDay({ tr, tier, compact }: { tr: TierState; tier: TierId; compact?: boolean }) {
  const cap = CAPS[tier];
  const now = new Date();
  const dayFrac = (now.getUTCHours() * 3600 + now.getUTCMinutes() * 60 + now.getUTCSeconds()) / 86400;
  return (
    <div className={cn("grid gap-1.5", compact ? "grid-cols-2" : "grid-cols-1 sm:grid-cols-2")}>
      {(["SWEEP", "PROPT"] as const).map((m) => {
        const ct = tr.day_ct?.[m] ?? 0;
        const turns = ct / cap;
        return (
          <Tooltip key={m}>
            <TooltipTrigger asChild>
              <div className="flex flex-col gap-1 rounded-md bg-raised/70 px-2 py-1.5 ring-1 ring-line">
                <div className="flex items-baseline justify-between gap-1 text-[9.5px]">
                  <span className={cn("font-semibold", m === "SWEEP" ? "text-accent" : "text-info")}>{m}</span>
                  <span className="text-fg-dim">today</span>
                </div>
                <div className="flex items-baseline justify-between gap-1">
                  <span className="num text-[12px] font-semibold">{ct.toLocaleString(undefined, { maximumFractionDigits: 0 })}<span className="text-[9.5px] font-normal text-fg-dim"> ct</span></span>
                  <span className={cn("num text-[10px]", turns >= 1 ? "text-warning" : "text-fg-muted")}>{turns.toFixed(1)}× cap</span>
                </div>
                {!compact && (
                  <Progress value={Math.min(100, (turns % 1 || (turns >= 1 ? 1 : 0)) * 100)} tone={turns >= 1 ? "warn" : "default"} instant className="h-[3px]" />
                )}
              </div>
            </TooltipTrigger>
            <TooltipContent>
              {m} ledger filled {ct.toFixed(1)} contracts so far today (UTC, {(dayFrac * 100).toFixed(0)}% of day elapsed) against
              a {cap}ct open cap — lots release after 5 min, so the cap recycles {turns.toFixed(1)}× so far
              (pace ≈{(turns / Math.max(dayFrac, 0.01)).toFixed(1)}×/day).
            </TooltipContent>
          </Tooltip>
        );
      })}
    </div>
  );
}
