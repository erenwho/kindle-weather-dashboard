#!/bin/sh
# 30-minute Jacksonville Weather Dashboard loop for Kindle Paperwhite 4 (10th Gen)
MODE="${1:-normal}"
UI_MODE="${2:-kiosk}"

BASE_URL="https://erenwho.github.io/kindle-weather-dashboard"
if [ "$MODE" = "flip" ]; then
    IMAGE_URL="$BASE_URL/kindle_pw4_flip.png"
else
    IMAGE_URL="$BASE_URL/kindle_pw4.png"
fi

LOCAL_IMG="/tmp/kindle_weather.png"
REFRESH_SECONDS=1800
REPAINT_SECONDS=60

find_fbink() {
    for p in /mnt/us/libkh/bin/fbink /mnt/us/linkss/bin/fbink /mnt/us/koreader/fbink /usr/bin/fbink /mnt/us/extensions/MRInstaller/bin/PW2/fbink; do
        if [ -x "$p" ]; then
            echo "$p"
            return 0
        fi
    done
    command -v fbink 2>/dev/null || true
}

FBINK="$(find_fbink)"

render_full() {
    if [ -n "$FBINK" ]; then
        "$FBINK" -c -f -g "file=$LOCAL_IMG,w=1072,h=1448"
    else
        eips -c
        eips -c
        eips -g "$LOCAL_IMG"
    fi
}

render_quiet() {
    if [ -n "$FBINK" ]; then
        "$FBINK" -g "file=$LOCAL_IMG,w=1072,h=1448"
    else
        eips -g "$LOCAL_IMG"
    fi
}

echo "[$(date)] Starting weather dashboard (mode=$MODE, ui=$UI_MODE, fbink=$FBINK)"

# Prevent screensaver
lipc-set-prop com.lab126.powerd preventScreenSaver 1 2>/dev/null || true

# Give KUAL time to exit cleanly
sleep 3

if [ "$UI_MODE" = "kiosk" ]; then
    # Stop Kindle UI so menus/status bars can NEVER pop up over the dashboard.
    # Because start.sh used setsid, this loop survives GUI shutdown.
    stop lab126_gui 2>/dev/null || /etc/init.d/framework stop 2>/dev/null || true
    # Wait for GUI teardown (and its white screen clear) to finish before drawing
    sleep 5
fi

while true; do
    lipc-set-prop com.lab126.cmd wirelessEnable 1 2>/dev/null || true

    TS="$(date +%s)"
    if curl -fsSL --connect-timeout 20 --max-time 45 "${IMAGE_URL}?t=${TS}" -o "${LOCAL_IMG}.tmp"; then
        mv "${LOCAL_IMG}.tmp" "$LOCAL_IMG"
        render_full
        echo "[$(date)] Refreshed OK"
    else
        echo "[$(date)] Download failed; keeping previous screen"
        [ -f "$LOCAL_IMG" ] && render_full
    fi

    if [ "$UI_MODE" = "overlay" ]; then
        # Quietly repaint local image every 60s to cover any stray Kindle bar/menu
        ELAPSED=0
        while [ "$ELAPSED" -lt "$REFRESH_SECONDS" ]; do
            sleep "$REPAINT_SECONDS"
            ELAPSED=$((ELAPSED + REPAINT_SECONDS))
            [ -f "$LOCAL_IMG" ] && render_quiet
        done
    else
        sleep "$REFRESH_SECONDS"
    fi
done
