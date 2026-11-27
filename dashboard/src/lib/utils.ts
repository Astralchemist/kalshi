import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export const fmt = {
  usd: (n: number | null | undefined, d = 2) =>
    n == null ? "—" : `${n < 0 ? "-" : ""}$${Math.abs(n).toFixed(d)}`,
  c: (n: number | null | undefined, d = 1) =>
    n == null ? "—" : `${n > 0 ? "+" : ""}${n.toFixed(d)}¢`,
  n: (n: number | null | undefined, d = 0) =>
    n == null ? "—" : n.toLocaleString(undefined, { maximumFractionDigits: d }),
  pct: (n: number | null | undefined, d = 1) =>
    n == null ? "—" : `${n >= 0 ? "+" : ""}${(100 * n).toFixed(d)}%`,
  t: (epochSec?: number) =>
    epochSec ? new Date(epochSec * 1000).toISOString().slice(11, 19) : "--:--:--",
};
