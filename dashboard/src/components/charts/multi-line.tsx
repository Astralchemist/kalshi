import * as React from "react";
import { cn } from "@/lib/utils";
import type { Point } from "@/lib/types";

export interface Series { key: string; label: string; color: string; points: Point[] }

/** multi-series line chart (SVG, no deps) with zero line, y-ticks and hover crosshair */
export function MultiLine({
  series,
  h = 200,
  fmt = (v: number) => v.toFixed(2),
  className,
}: {
  series: Series[];
  h?: number;
  fmt?: (v: number) => string;
  className?: string;
}) {
  const ref = React.useRef<HTMLDivElement>(null);
  const [w, setW] = React.useState(600);
  const [hx, setHx] = React.useState<number | null>(null);
  React.useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    setW(Math.max(200, el.clientWidth));
    const ro = new ResizeObserver(([e]) => setW(Math.max(200, e.contentRect.width)));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const all = series.flatMap((s) => s.points);
  if (all.length < 2) {
    return (
      <div ref={ref} className={cn("grid place-items-center rounded-md skel text-[10.5px] text-fg-dim", className)} style={{ height: h }}>
        collecting series — first points land within ~30s
      </div>
    );
  }
  const padL = 46, padR = 8, padT = 8, padB = 18;
  const t0 = Math.min(...all.map((p) => p.t)), t1 = Math.max(...all.map((p) => p.t));
  let lo = Math.min(0, ...all.map((p) => p.v)), hi = Math.max(0, ...all.map((p) => p.v));
  if (hi - lo < 1e-6) { hi += 1; lo -= 1; }
  const padV = (hi - lo) * 0.1; lo -= padV; hi += padV;
  const X = (t: number) => padL + ((t - t0) / Math.max(1, t1 - t0)) * (w - padL - padR);
  const Y = (v: number) => padT + (1 - (v - lo) / (hi - lo)) * (h - padT - padB);
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((f) => lo + (hi - lo) * f);
  const tHover = hx == null ? null : t0 + ((hx - padL) / Math.max(1, w - padL - padR)) * (t1 - t0);
  const nearest = (pts: Point[]) =>
    tHover == null || !pts.length ? null : pts.reduce((a, b) => (Math.abs(b.t - tHover) < Math.abs(a.t - tHover) ? b : a));
  const fmtT = (t: number) => new Date(t * 1000).toISOString().slice(11, 16);

  return (
    <div ref={ref} className={cn("relative", className)}>
      <svg
        width={w}
        height={h}
        className="block select-none"
        onMouseMove={(e) => {
          const r = (e.currentTarget as SVGSVGElement).getBoundingClientRect();
          const x = e.clientX - r.left;
          setHx(x >= padL && x <= w - padR ? x : null);
        }}
        onMouseLeave={() => setHx(null)}
      >
        {ticks.map((v, i) => (
          <g key={i}>
            <line x1={padL} x2={w - padR} y1={Y(v)} y2={Y(v)} className="stroke-line" strokeDasharray="2 4" />
            <text x={padL - 6} y={Y(v) + 3} textAnchor="end" className="fill-fg-dim num" fontSize={9}>{fmt(v)}</text>
          </g>
        ))}
        <line x1={padL} x2={w - padR} y1={Y(0)} y2={Y(0)} className="stroke-line-2" />
        <text x={padL} y={h - 4} className="fill-fg-dim num" fontSize={9}>{fmtT(t0)}Z</text>
        <text x={w - padR} y={h - 4} textAnchor="end" className="fill-fg-dim num" fontSize={9}>{fmtT(t1)}Z</text>
        {series.map((s) =>
          s.points.length > 1 ? (
            <path
              key={s.key}
              d={s.points.map((p, i) => `${i ? "L" : "M"}${X(p.t).toFixed(1)} ${Y(p.v).toFixed(1)}`).join(" ")}
              fill="none"
              stroke={s.color}
              strokeWidth={1.75}
              strokeLinejoin="round"
            />
          ) : null,
        )}
        {series.map((s) => {
          const p = s.points.at(-1);
          return p ? <circle key={s.key} cx={X(p.t)} cy={Y(p.v)} r={3} fill={s.color} /> : null;
        })}
        {hx != null && <line x1={hx} x2={hx} y1={padT} y2={h - padB} className="stroke-fg-dim" strokeDasharray="3 3" />}
        {hx != null && series.map((s) => {
          const p = nearest(s.points);
          return p ? <circle key={s.key} cx={X(p.t)} cy={Y(p.v)} r={3.5} fill={s.color} className="stroke-surface" strokeWidth={2} /> : null;
        })}
      </svg>
      {hx != null && tHover != null && (
        <div
          className="pointer-events-none absolute top-1 z-10 rounded-md bg-raised px-2 py-1.5 text-[10px] shadow-lg ring-1 ring-line-2"
          style={{ left: Math.min(hx + 10, w - 150) }}
        >
          <div className="num pb-0.5 text-fg-dim">{fmtT(tHover)} UTC</div>
          {series.map((s) => {
            const p = nearest(s.points);
            return (
              <div key={s.key} className="flex items-center justify-between gap-3">
                <span className="flex items-center gap-1.5"><span className="size-2 rounded-full" style={{ background: s.color }} />{s.label}</span>
                <span className="num font-semibold">{p ? fmt(p.v) : "—"}</span>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
