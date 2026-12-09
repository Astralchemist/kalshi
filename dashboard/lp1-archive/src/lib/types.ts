/** Mirrors tools/dashserv.py snapshot.json schema v1 */

export type TierId = "T600" | "T1000" | "T2500";
export const TIERS: TierId[] = ["T600", "T1000", "T2500"];

export interface ModelLedger {
  fills: number;
  q_open: number;
  n_ev: number;
  lock: number;
  long_q?: number;   // maker BOUGHT YES (taker bought NO) — cash paid
  short_q?: number;  // maker SOLD YES — venue margin posted
  long_lock?: number;   // Σ ep·q
  short_lock?: number;  // Σ (1−ep)·q
}

export interface Anatomy {
  free: number;
  committed: number;
  long_cash: number;
  short_margin: number;
  long_q: number;
  short_q: number;
  wc_theoretical: number;      // CAP_TOT × 2 bands (absolute ceiling)
  realistic_max_lock: number;  // observed committed-$/ct × WC
  safety_multiple: number | null;
  working: string;
}

export interface LadderRung {
  val: number;      // settle-basis bucket value
  thr: number;      // prorated threshold (negative)
  used: number;     // 0..1 fraction of threshold consumed by loss
  trips: number;
  tripped: boolean;
}

export interface CritModel {
  model: "SWEEP" | "PROPT";
  settled_pnl: number;      // $ realized inside P-window (this model band)
  ct: number;              // contracts settled-realized in window
  exp_c: number | null;    // realized cents/contract in window
  wl: [number, number];
  events: number;
  pct_of_ct_min: number;   // progress toward P1's ct >= 8,000 requirement
}

export interface CritState {
  in_window: boolean;
  window: string;
  sweep: CritModel;
  propt: CritModel;
  p1_thr: { exp_c: number; ct: number; events: number };
  days: Record<string, number>;   // UTC-date -> settle-$ that date (PROPT basis)
  days_pos: number;
  days_tot: number;
  maxdd: number;                  // negative $ vs deposit (P4)
}

export interface TierState {
  deposit: number;
  cap_tot: number;
  conc_ev: number;
  open: number;
  lock: number;                    // exact committed $ = long cash + short margin (both bands)
  worst_case: number;
  fills_tot: number;
  misses: number;
  wl: [number, number];
  realized_settle: number;
  ledgers: Record<"SWEEP" | "PROPT", ModelLedger>;
  anatomy: Anatomy;
  crit?: CritState;
  pending?: { n: number; ct: number };   // released lots awaiting settled results
  day_ct?: Record<"SWEEP" | "PROPT", number>; // contracts filled today (UTC) per ledger
  unreal?: number;                        // mark-to-mid $ of all unsettled lots (telemetry)
  unreal_cov?: number;                    // share of unsettled lots that had a live mid
}

export interface EventRow {
  ev: string; city: string;
  q: Record<TierId, number>;      // SWEEP-band ct (vs per-event conc ceiling)
  q_all?: Record<TierId, number>; // both bands, per account
  lock_t?: Record<TierId, number>;// exact committed $ per account (both bands)
  lock: number;                   // legacy pooled figure — do not show per account
  worst: number;
  pinned: boolean;
}

export interface MarketRow {
  tk: string; bb: number; ba: number; spread_c: number;
  mid: number; d_mid_5m: number | null;
  hit_share: number; age_s: number; prints60: number; on60: number;
}

export interface Point { t: number; v: number }

export interface LotRow {
  tk: string; ev: string; lock: number;
  sqLq: number; sqSq: number;   // SWEEP band long/short qty
  ptLq: number; ptSq: number;   // PROPT band long/short qty
  avgLq: number; avgSq: number; // ct-weighted avg entry prices (0..1)
  n: number;
}

export interface Snapshot {
  v: 1;
  t: number;                        // snapshot epoch seconds
  engine_hb_age: number;            // s since last paper.log heartbeat
  cyc: number; err: number;
  regime: "PREXMAS" | "XMASWK" | "POST";
  days_to_verdict: number;

  books_ps: number; trades_pm: number; dec_pm: number;
  on_rate_1h: number; on_total_dec: number; off_chase_1h: number; off_thin_1h: number;

  kpi: {
    deposits_tot: number; lock_tot: number; lock_pct_base: number;
    open_ct: number; cap_tot_all: number;
    realized_settle: number; realized_note?: string;
    wl: [number, number];
    worst_case_tot: number;
  };

  tiers: Record<TierId, TierState>;

  positions: EventRow[];
  markets: MarketRow[];
  lots?: LotRow[];
  lots_t?: Record<TierId, LotRow[]>;
  rings_t?: Record<TierId, { equity: Point[]; lock_hist: Point[]; unreal?: Point[]; total?: Point[] }>;
  ladder?: Record<TierId, Record<"day" | "week" | "month", LadderRung>>;
  day_realized?: Record<TierId, Record<string, number>>;

  rings: {
    equity: Point[];               // settle-cum daily steps + intra tick merge
    mid_now: Point[];              // open-exposure mark-to-mid $ now
    lock_hist: Point[];
    pulse_books: Point[];          // books/s
    pulse_trades: Point[];         // trades/min
    dec_mix: Point[];              // on-rate per minute
  };

  activity: { t: number; kind: "EVF" | "HALT-VIRTUAL" | "ENGINE" | "SNAP"; msg: string }[];

  /** engine coverage: book gaps and what they cost in unobserved paper fills (telemetry only) */
  coverage?: Coverage;
}

export interface CoverageGap {
  a: number; b: number;      // gap start/end epoch s (b = now while open)
  dur_s: number;
  exp_fills: number;         // non-MISS fills the engine would likely have made
  exp_ct: number;            // contracts (Σ q) likewise
  open: boolean;             // still down
}

export interface Coverage {
  since: number;             // first book snapshot
  span_s: number; down_s: number;
  uptime_pct: number;
  gaps: CoverageGap[];       // last 20
  n_gaps: number;
  lost_fills: number; lost_ct: number;
  profile_h: number;         // hours of up-time the rate profile is built from
  rate_fph: number[];        // 24 × expected fills/hour by UTC clock-hour
  basis: string;
}
