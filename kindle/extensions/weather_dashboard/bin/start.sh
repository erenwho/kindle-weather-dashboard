#!/bin/sh
# Launches the 30-minute weather dashboard loop cleanly detached from KUAL.
MODE="${1:-normal}"
UI_MODE="${2:-kiosk}"
BASE_DIR="/mnt/us/extensions/weather_dashboard"
PID_FILE="/tmp/weather_dashboard.pid"
LOG_FILE="$BASE_DIR/weather.log"

# Stop any previous instance first
if [ -f "$PID_FILE" ]; then
    OLD_PID="$(cat "$PID_FILE" 2>/dev/null)"
    [ -n "$OLD_PID" ] && kill "$OLD_PID" 2>/dev/null || true
    rm -f "$PID_FILE"
fi

# Detach cleanly into its own session so KUAL/GUI shutdown doesn't kill the loop
if command -v setsid >/dev/null 2>&1; then
    setsid /bin/sh "$BASE_DIR/bin/loop.sh" "$MODE" "$UI_MODE" </dev/null >> "$LOG_FILE" 2>&1 &
else
    nohup /bin/sh "$BASE_DIR/bin/loop.sh" "$MODE" "$UI_MODE" </dev/null >> "$LOG_FILE" 2>&1 &
fi
echo $! > "$PID_FILE"
