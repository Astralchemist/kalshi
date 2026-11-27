/** Mirrors tools/dashserv.py snapshot.json schema v1 */

export type TierId = "T600" | "T1000" | "T2500";
export const TIERS: TierId[] = ["T600", "T1000", "T2500"];

export interface ModelLedger {
  fills: number;        // lifetime fill events
  q_open: number;      // open contracts
  n_ev: number;        // distinct events with exposure
  lock: number;         // $ locked (open lots, max(p,1-p)*q)
}

export interface TierState {
  deposit: number;
  cap_tot: number;
  conc_ev: number;
  open: number;                    // total open ct across models (SWEEP view)
  lock: number;                    // $ locked
  worst_case: number;              // max-loss if every open lot pays $0/loses fully
  fills_tot: number;
  misses: number;
  wl: [number, number];            // [wins, losses] released lots w/ book ref
  realized_settle: number;         // $ resolved via settled EVs (next-morning lag)
  ledgers: Record<"SWEEP" | "PROPT", ModelLedger>;
}

export interface EventRow {
  ev: string; city: string;
  q: Record<TierId, number>;
  lock: number;
  worst: number;
  pinned: boolean;
}

export interface MarketRow {
  tk: string; bb: number; ba: number; spread_c: number;
  mid: number; d_mid_5m: number | null;
  hit_share: number; age_s: number; prints60: number; on60: number;
}

export interface Point { t: number; v: number }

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

  rings: {
    equity: Point[];               // settle-cum daily steps + intra tick merge
    mid_now: Point[];              // open-exposure mark-to-mid $ now
    lock_hist: Point[];
    pulse_books: Point[];          // books/s
    pulse_trades: Point[];         // trades/min
    dec_mix: Point[];              // on-rate per minute
  };

  activity: { t: number; kind: "EVF" | "HALT-VIRTUAL" | "ENGINE" | "SNAP"; msg: string }[];
}
