#!/bin/sh
# Launches the 30-minute weather dashboard loop in the background.
MODE="${1:-normal}"
BASE_DIR="/mnt/us/extensions/weather_dashboard"
PID_FILE="/tmp/weather_dashboard.pid"
LOG_FILE="$BASE_DIR/weather.log"

# Stop any previous instance first
if [ -f "$PID_FILE" ]; then
    OLD_PID="$(cat "$PID_FILE" 2>/dev/null)"
    [ -n "$OLD_PID" ] && kill "$OLD_PID" 2>/dev/null || true
    rm -f "$PID_FILE"
fi

nohup /bin/sh "$BASE_DIR/bin/loop.sh" "$MODE" >> "$LOG_FILE" 2>&1 &
echo $! > "$PID_FILE"
