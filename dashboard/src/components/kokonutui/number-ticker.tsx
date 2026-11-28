import * as React from "react";
import { cn } from "@/lib/utils";

/* KokonutUI-style NumberTicker — spring count-up on every value change.
   rAF + expo-out with a gentle overshoot tail; mono numerals by default. */

export function NumberTicker({
  value,
  className,
  delay = 0,
  duration = 900,
  precision = 0,
  prefix = "",
  suffix = "",
  plus = false,
}: {
  value: number;
  className?: string;
  delay?: number;
  duration?: number;
  precision?: number;
  prefix?: string;
  suffix?: string;
  plus?: boolean;
}) {
  const [display, setDisplay] = React.useState(0);
  // what is on screen right now — each new animation starts from here, so a value change that lands
  // mid-animation (snapshot polls every 4s) never restarts from a stale number
  const curRef = React.useRef(0);

  React.useEffect(() => {
    const from = curRef.current;
    const to = value;
    if (from === to || document.hidden) { curRef.current = to; setDisplay(to); return; }
    let raf = 0;
    let startTs = 0;
    const ease = (t: number) => {
      // expo-out with tiny overshoot tail (kokonut spring feel)
      const p = Math.min(1, t);
      return 1 - Math.pow(2, -12 * p) + (p < 1 ? 0 : 0.0005 * Math.sin((p - 1) * 14));
    };
    const step = (ts: number) => {
      if (!startTs) startTs = ts;
      const t = (ts - startTs) / duration;
      if (t >= 1) {
        curRef.current = to;
        setDisplay(to);
        return;
      }
      curRef.current = from + (to - from) * ease(t);
      setDisplay(curRef.current);
      raf = requestAnimationFrame(step);
    };
    const timer = setTimeout(() => { raf = requestAnimationFrame(step); }, delay);
    return () => { clearTimeout(timer); cancelAnimationFrame(raf); };
  }, [value, delay, duration]);

  const abs = Math.abs(display);
  const text = abs.toLocaleString(undefined, {
    minimumFractionDigits: precision,
    maximumFractionDigits: precision,
  });
  return (
    <span className={cn("num", className)}>
      {display < 0 ? "−" : plus && display > 0 ? "+" : ""}{prefix}{text}{suffix}
    </span>
  );
}
