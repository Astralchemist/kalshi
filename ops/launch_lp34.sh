#!/usr/bin/env bash
# launch_lp34.sh — install and start LP3 (wedge) + LP4 (ladder-set) for the next contract window.
# Idempotent: safe to re-run. Creates data dirs, links units, enables+starts engines, obs, ev timers.
# LP3 and LP4 share ONE obs recorder (kalshi4-obs -> data/lp3/obs_metar.jsonl); both engines read it.
set -eu
cd "$(dirname "$0")/.." || exit 1
U=~/.config/systemd/user
mkdir -p data/lp3 data/lp4

# sanity: frozen hashes must verify before launch
shasum -a 256 -c studies/07-lp3-wedge/preregLP3.sha256 >/dev/null || { echo "LP3 hash FAIL"; exit 1; }
shasum -a 256 -c studies/08-lp4-ladder/preregLP4.sha256 >/dev/null || { echo "LP4 hash FAIL"; exit 1; }
echo "hashes OK"

for unit in kalshi4-obs.service kalshi4-paper.service kalshi4-ev.service kalshi4-ev.timer \
            kalshi5-paper.service kalshi5-ev.service kalshi5-ev.timer; do
  systemctl --user link "$PWD/ops/$unit"
done
systemctl --user daemon-reload

systemctl --user enable --now kalshi4-obs.service
systemctl --user enable --now kalshi4-paper.service
systemctl --user enable --now kalshi4-ev.timer
systemctl --user enable --now kalshi5-paper.service
systemctl --user enable --now kalshi5-ev.timer

echo "--- status ---"
systemctl --user is-active kalshi4-obs kalshi4-paper kalshi5-paper | paste -sd' '
echo "LP3 + LP4 launched. Watch: ops/status4.sh  ops/status5.sh"
