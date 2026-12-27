#!/bin/sh
# One-shot test: fetches the dashboard PNG once and renders it without entering the loop.
MODE="${1:-normal}"
BASE_URL="https://erenwho.github.io/kindle-weather-dashboard"
if [ "$MODE" = "flip" ]; then
    IMAGE_URL="$BASE_URL/kindle_pw4_flip.png"
else
    IMAGE_URL="$BASE_URL/kindle_pw4.png"
fi

LOCAL_IMG="/tmp/kindle_weather.png"
TS="$(date +%s)"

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

if curl -fsSL --connect-timeout 20 --max-time 45 "${IMAGE_URL}?t=${TS}" -o "${LOCAL_IMG}.tmp"; then
    mv "${LOCAL_IMG}.tmp" "$LOCAL_IMG"
    if [ -n "$FBINK" ]; then
        "$FBINK" -c -f -g "file=$LOCAL_IMG,w=1072,h=1448"
    else
        eips -c
        eips -g "$LOCAL_IMG"
    fi
fi
