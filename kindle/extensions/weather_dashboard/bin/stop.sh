#!/bin/sh
# Stops the weather dashboard loop and restores the normal Kindle UI & screensaver.
PID_FILE="/tmp/weather_dashboard.pid"

if [ -f "$PID_FILE" ]; then
    PID="$(cat "$PID_FILE" 2>/dev/null)"
    [ -n "$PID" ] && kill "$PID" 2>/dev/null || true
    rm -f "$PID_FILE"
fi

lipc-set-prop com.lab126.powerd preventScreenSaver 0 2>/dev/null || true
start lab126_gui 2>/dev/null || /etc/init.d/framework start 2>/dev/null || true
