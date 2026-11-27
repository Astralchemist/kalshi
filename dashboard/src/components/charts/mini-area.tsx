import * as React from "react";
import { cn } from "@/lib/utils";
import type { Point } from "@/lib/types";

/* Hand-rolled micro charts (SVG, no heavy deps) — reui-analytics visual pattern:
   headline-adjacent area spark with gradient fill + last-point pulse dot.
   Colour follows the single-accent / functional rule. */

function buildPath(points: Point[], w: number, h: number, pad = 2): { line: string; area: string; last: [number, number] | null; min: number; max: number } {
  if (!points.length) return { line: "", area: "", last: null, min: 0, max: 0 };
  const vs = points.map((p) => p.v);
  let min = Math.min(...vs), max = Math.max(...vs);
  if (max - min < 1e-9) { max += 1e-9 }
  min -= (max - min) * 0.08; max += (max - min) * 0.16;
  const t0 = points[0].t, t1 = points[points.length - 1].t || t0 + 1;
  const X = (t: number) => pad + ((t - t0) / Math.max(t1 - t0, 1)) * (w - pad * 2);
  const Y = (v: number) => h - pad - ((v - min) / (max - min)) * (h - pad * 2);
  let line = `M ${X(points[0].t)} ${Y(vs[0])}`;
  for (let i = 1; i < points.length; i++) line += ` L ${X(points[i].t)} ${Y(vs[i])}`;
  const areaPath = `${line} L ${X(t1)} ${h} L ${X(t0)} ${h} Z`;
  return { line, area: areaPath, last: [X(t1), Y(vs[vs.length - 1])], min, max };
}

const Solid = ({ id, color }: { id: string; color: string }) => {
  if (!id) return null;
  return React.createElement("linearGradient", { id, x1: 0, y1: 0, x2: 0, y2: 1 },
    React.createElement("stop", { offset: "0%", stopColor: color, stopOpacity: 0.28 }),
    React.createElement("stop", { offset: "100%", stopColor: color, stopOpacity: 0.02 }),
  );
};

export function MiniArea({
  points,
  w = 280,
  h = 44,
  tone = "accent",
  className,
}: {
  points: Point[];
  w?: number;
  h?: number;
  tone?: "accent" | "danger" | "info" | "neutral";
  className?: string;
}) {
  const colors = {
    accent: "#17c964",
    danger: "#ff5c5c",
    info: "#57b6ff",
    neutral: "rgba(255,255,255,0.55)",
  }[tone];
  const gid = React.useId();
  const { line, area, last } = React.useMemo(() => buildPath(points, w, h), [points, w, h]);
  return (
    <svg
      viewBox={`0 0 ${w} ${h}`}
      preserveAspectRatio="none"
      className={cn("block w-full select-none", className)}
      style={{ height: h }}
    >
      <defs>{Solid({ id: gid.replace(/:/g, ""), color: colors })}</defs>
      <path d={area} fill={`url(#${gid})`} />
      <path d={line} fill="none" stroke={colors} strokeWidth={1.4} strokeLinejoin="round" strokeLinecap="round" />
      {last && (
        <>
          <circle cx={last[0]} cy={last[1]} r={2.4} fill={colors} />
          <circle cx={last[0]} cy={last[1]} r={4} fill={colors} opacity={0.18} />
        </>
      )}
    </svg>
  );
}
