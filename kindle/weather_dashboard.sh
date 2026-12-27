#!/bin/sh
# Kindle Paperwhite 4 (10th Gen) Weather Dashboard Refresh Loop
# Requires: Jailbroken Kindle + FBInk (or eips fallback)
# Place on Kindle at: /mnt/us/weather/weather_dashboard.sh

IMAGE_URL="https://erenwho.github.io/kindle-weather-dashboard/kindle_pw4.png"
LOCAL_IMG="/tmp/kindle_weather.png"
REFRESH_SECONDS=1800  # 30 minutes
FBINK="/mnt/us/linkss/bin/fbink"
[ ! -x "$FBINK" ] && FBINK="/mnt/us/koreader/fbink"
[ ! -x "$FBINK" ] && FBINK="fbink"

render_image() {
    if command -v "$FBINK" >/dev/null 2>&1 || [ -x "$FBINK" ]; then
        "$FBINK" -c -f -g "file=$LOCAL_IMG,w=1072,h=1448"
    else
        eips -c
        eips -c
        eips -g "$LOCAL_IMG"
    fi
}

# Stop Kindle UI / screensaver while dashboard mode is running
/etc/init.d/framework stop 2>/dev/null || stop lab126_gui 2>/dev/null || true
lipc-set-prop com.lab126.powerd preventScreenSaver 1 2>/dev/null || true

while true; do
    # Ensure Wi-Fi is awake
    lipc-set-prop com.lab126.cmd wirelessEnable 1 2>/dev/null || true
    sleep 5

    # Download fresh dashboard PNG
    if curl -fsSL --connect-timeout 20 --max-time 40 "$IMAGE_URL" -o "${LOCAL_IMG}.tmp"; then
        mv "${LOCAL_IMG}.tmp" "$LOCAL_IMG"
        render_image
    elif [ -f "$LOCAL_IMG" ]; then
        # Keep showing last valid dashboard if Wi-Fi blipped
        render_image
    fi

    # Sleep 30 minutes (for plugged-in desk use; swap to rtcwake for battery deep-sleep)
    sleep "$REFRESH_SECONDS"
done
