import * as React from "react";
import type { Snapshot } from "@/lib/types";

/** Polls public/snapshot.json (written atomically by tools/dashserv.py every ~5s).
 *  Returns latest snapshot + its age in seconds (ticked every second between polls). */
export function useSnapshot(url = "/snapshot.json", pollMs = 4000) {
  const [snap, setSnap] = React.useState<Snapshot | null>(null);
  const [age, setAge] = React.useState<number>(999);
  const [err, setErr] = React.useState<string | null>(null);

  const load = React.useCallback(async () => {
    try {
      const r = await fetch(`${url}?_=${Date.now()}`, { cache: "no-store" });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const j = (await r.json()) as Snapshot;
      setSnap(j);
      setAge(Math.max(0, Math.round(Date.now() / 1000 - j.t)));
      setErr(null);
    } catch (e) {
      setErr(String((e as Error).message ?? e));
    }
  }, [url]);

  React.useEffect(() => {
    load();
    const p = setInterval(load, pollMs);
    return () => clearInterval(p);
  }, [load, pollMs]);

  React.useEffect(() => {
    const a = setInterval(() => {
      setSnap((s) => s); // re-render for live counters
      setAge((a) => a + 1);
    }, 1000);
    return () => clearInterval(a);
  }, []);

  return { snap, age, err };
}
