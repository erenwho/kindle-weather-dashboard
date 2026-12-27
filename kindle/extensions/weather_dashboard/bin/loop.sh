#!/bin/sh
# 30-minute Jacksonville Weather Dashboard loop for Kindle Paperwhite 4 (10th Gen)
MODE="${1:-normal}"
BASE_URL="https://erenwho.github.io/kindle-weather-dashboard"
if [ "$MODE" = "flip" ]; then
    IMAGE_URL="$BASE_URL/kindle_pw4_flip.png"
else
    IMAGE_URL="$BASE_URL/kindle_pw4.png"
fi

LOCAL_IMG="/tmp/kindle_weather.png"
REFRESH_SECONDS=1800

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

render_image() {
    if [ -n "$FBINK" ]; then
        "$FBINK" -c -f -g "file=$LOCAL_IMG,w=1072,h=1448"
    else
        eips -c
        eips -c
        eips -g "$LOCAL_IMG"
    fi
}

echo "[$(date)] Starting weather dashboard (mode=$MODE, url=$IMAGE_URL)"

# Pause Kindle GUI & screensaver while dashboard mode is active
lipc-set-prop com.lab126.powerd preventScreenSaver 1 2>/dev/null || true
sleep 2
stop lab126_gui 2>/dev/null || /etc/init.d/framework stop 2>/dev/null || true

while true; do
    # Wake Wi-Fi if asleep
    lipc-set-prop com.lab126.cmd wirelessEnable 1 2>/dev/null || true
    sleep 5

    # Cache-busting query string so CDN/proxy always serves fresh PNG
    TS="$(date +%s)"
    if curl -fsSL --connect-timeout 20 --max-time 45 "${IMAGE_URL}?t=${TS}" -o "${LOCAL_IMG}.tmp"; then
        mv "${LOCAL_IMG}.tmp" "$LOCAL_IMG"
        render_image
        echo "[$(date)] Refreshed OK"
    else
        echo "[$(date)] Download failed; keeping previous screen"
        [ -f "$LOCAL_IMG" ] && render_image
    fi

    sleep "$REFRESH_SECONDS"
done
