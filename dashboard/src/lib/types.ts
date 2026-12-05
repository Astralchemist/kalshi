/** Mirrors tools/dashserv_v2.py snapshot.json schema v2 (LP2 · STUDY A4 · Window A CROSS-FAST, criteria per amendment A5) */

export type TierId = "T100" | "T600" | "T1000" | "T2500";
export const TIERS: TierId[] = ["T100", "T600", "T1000", "T2500"];
export type Arm = "CROSS30" | "CROSS60" | "CROSS120";
export const ARMS: Arm[] = ["CROSS30", "CROSS60", "CROSS120"];

export interface Point { t: number; v: number }

export interface ArmStats {
  n: number; ct: number;           // resolved exits / contracts
  net: number; fees: number; gross: number;   // $ (net = gross − taker fees)
  exp_c: number | null;            // net ¢ per contract
  wl: [number, number];
  unres: number;                   // exits with no book within ±30s
  fills: number; ct_filled: number;
}

export interface OpenArm { lots: number; ct: number; committed: number }

export interface Crit {
  p1: { exp_c: number | null; ct: number; events: number; ci: [number, number, number] | null; ok_text: boolean; ok_code: boolean };
  p3: { pos: number; days: number; frac: number | null; ok: boolean };
  p4: { maxdd: number; ok: boolean };
  p7: { trips: number; open_ct: number; limit: number; ok: boolean };
}

export interface DayRow { day: number; date: string; net: number }

export interface TierState {
  deposit: number; cap_tot: number; conc_ev: number;
  arms: Record<Arm, ArmStats>;
  open: Record<Arm, OpenArm>;
  crit: Crit;
  days: DayRow[];
  misses: number;
  equity: Record<Arm, Point[]>;
  /** real-time risk = max loss of lots open right now on the 30s verdict arm (long p·q + short (1−p)·q) */
  risk: { now: number; pct: number; lots: number; ct: number; all_arms: number };
  last_exit_t: number | null;   // epoch s of latest resolved 30s exit
  vol_ct: number;               // contracts filled on the 30s arm (window)
}

export interface MarketRow {
  tk: string; bb: number; ba: number; spread_c: number; mid: number;
  d_mid_5m: number | null; bid_share: number | null; age_s: number;
  prints_1h: number; on_1h: number;
}

export interface ExitRow {
  t: number; tier: TierId; model: Arm; tk: string; side: "LONG" | "SHORT";
  ep: number; xp: number; q: number; fee: number; pnl: number; c_ct: number;
}

export interface Snapshot {
  v: 2; study: "LP2" | "LP3" | "LP4"; window: "A" | "B"; mode: string; t: number;
  win_from: number; win_to: number; primary: Arm; models: Arm[];
  engine: { hb_age: number | null; cyc: number; err: number; killed: boolean; restarts: number; starts: string[]; log: string[] };
  ops: { cyc_tot: number; err_cycles: number; gaps120: number; gaps120_s: number; longest_gap_s: number; books_tick: number; trades_tick: number; p5_ok: boolean };
  gate: { on_1h: number | null; n_1h: number; chase_1h: number; thin_1h: number; on_window: number | null; n_window: number; med_spacing_s: number | null; p6_ok: boolean };
  thr: { p1: { exp_c: number; ct: number; events: number }; p3: number; p6: [number, number, number]; p7_mult: number };
  tiers: Record<TierId, TierState>;
  markets: MarketRow[];
  recent: ExitRow[];
  activity: { t: number; kind: "DASH" | "ENGINE" | "P7" | "KILL" | "UNRES"; msg: string }[];
}
