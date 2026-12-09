#!/usr/bin/env bash
# watch_cf_url.sh — if the quick-tunnel URL changed (tunnel restarted), record the new one loudly.
# Quick tunnels mint a new hostname on restart; this keeps the current URL discoverable.
set -u
cd /home/bob/kalshi || exit 1
LOG=data/lp1/cloudflared34.log
CUR_FILE=data/lp1/.cf34.url
NEW=$(grep -oE "https://[a-z0-9-]+\.trycloudflare\.com" "$LOG" 2>/dev/null | tail -1)
[ -z "$NEW" ] && exit 0
OLD=$(cat "$CUR_FILE" 2>/dev/null || true)
if [ "$NEW" != "$OLD" ]; then
  echo "$NEW" > "$CUR_FILE"
  echo "[$(date -u +%FT%TZ)] tunnel URL -> $NEW" >> data/lp1/.cf34.changes
fi
