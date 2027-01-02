#!/bin/bash
# lwkeep.sh END_EPOCH : every 2 minutes, restart helpers that died or that hold a dead working folder. On 1 Jan 18:09 the external drive dropped out and came back: this Mac's
# bench worker and the public watcher died, and the submit loop, the round chain and pfwatch ran on in a revoked folder, doing nothing, for two hours.
S=/Volumes/pics/kaggle/santa/work; D=/Volumes/pics/kaggle/santa/elfsearch/cpp; END=$1
note() { echo "$(date '+%d %H:%M') keeper: $* was down or cut off from the drive: restarted" >> "$S/night/chain.log"; }
pids() { ps -axo pid,command | grep -E "$1" | awk '{print $1}'; }
alive() {   # alive REGEX : at least one process of mine, and its working folder still exists; cut-off ones are stopped with their children
  local p ok=1
  for p in $(pids "$1"); do
    if lsof -a -p "$p" -d cwd -Fn 2>/dev/null | grep -q '^n/Volumes/pics/'; then ok=0; else pkill -P "$p"; kill "$p"; fi
  done; return $ok
}
keep() {
  while [ "$(date +%s)" -lt "$END" ]; do
    if [ -s "$S/lw/worker.py" ] && [ -s "$S/farm/token" ] && [ -s "$D/autopilot6.sh" ]; then
      alive "[w]orker\.py mac-local$" || { note local worker; ( cd "$S/lw" && NAME=mac-local MASTER=http://127.0.0.1:8766 TOKEN="$(cat "$S/farm/token")" SLOTS=5 nohup python3 worker.py mac-local >> worker.log 2>&1 < /dev/null & ); }
      alive "[p]ubwatch\.sh [0-9]+$" || { note public watcher; ( cd "$D" && nohup ./pubwatch.sh "$END" >> "$S/night/pubwatch.log" 2>&1 < /dev/null & ); }
      alive "[a]utopilot6\.sh [0-9]+$" || { note submit loop; ( cd "$D" && nohup ./autopilot6.sh "$END" >> "$S/night/autopilot.log" 2>&1 < /dev/null & ); }
      alive "[p]fwatch\.py [0-9]+$" || { note fresh-record watcher; ( cd "$D" && nohup python3 "$S/pfwatch.py" "$END" >> "$S/night/pfwatch.log" 2>&1 < /dev/null & ); }
      [ -e "$S/night/daychain9.done" ] || alive "[d]aychain9\.sh$" || { note round chain; ( cd "$D" && nohup bash "$S/daychain9.sh" >> "$S/night/daychain9.log" 2>&1 < /dev/null & ); }
      alive "[d]atasave\.sh [0-9]+$" || { note data history; ( cd "$D" && nohup bash "$S/datasave.sh" 1801180740 > /dev/null 2>&1 < /dev/null & ); }
      alive "[q]guard\.sh [0-9]+$" || { note queue order; ( cd "$D" && nohup bash "$S/qguard.sh" "$END" > /dev/null 2>&1 < /dev/null & ); }
      alive "[b]enchkeep\.sh [0-9]+$" || { note server keeper; ( cd "$D/farm" && nohup ./benchkeep.sh "$END" > /dev/null 2>&1 < /dev/null & ); }
    fi
    sleep 120
  done
}
keep
