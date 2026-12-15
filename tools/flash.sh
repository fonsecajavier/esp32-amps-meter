#!/bin/sh
# Compile + upload a sketch while tools/monitor.sh is running: pauses the monitor, uploads,
# and the monitor loop picks the port back up by itself.
# Usage: tools/flash.sh <sketch dir> [port]
#        tools/flash.sh <sketch dir> <board ip>    upload over WiFi (OTA). The password is
#                                                  read from OTA_PASS in <sketch dir>/secrets.h
#        OTA_VIA=user@host tools/flash.sh <sketch dir> <board ip>   same, but pushed from that
#                                                  machine over ssh (when this Mac's shell
#                                                  is not allowed to open LAN sockets)
set -e
SKETCH="${1:?usage: tools/flash.sh <sketch dir> [port | board ip]}"
case "$2" in
  *.*.*.*)   # an IP address: compile, then push the .bin with the core's espota.py
    PASS=$(sed -n 's/^#define OTA_PASS *"\(.*\)".*/\1/p' "$SKETCH/secrets.h")
    [ -n "$PASS" ] || { echo "no OTA_PASS in $SKETCH/secrets.h"; exit 1; }
    ESPOTA=$(ls "$HOME"/Library/Arduino15/packages/esp32/hardware/esp32/*/tools/espota.py | tail -1)
    OUT=$(mktemp -d)
    arduino-cli compile "$SKETCH" --output-dir "$OUT"
    BIN="$OUT/$(basename "$SKETCH").ino.bin"
    if [ -n "$OTA_VIA" ]; then   # OTA_VIA=user@host: push from that machine (e.g. the Pi) over ssh
      ssh "$OTA_VIA" 'mkdir -p ~/ota' && scp -q "$BIN" "$ESPOTA" "$OTA_VIA:ota/"
      ssh "$OTA_VIA" "python3 ~/ota/espota.py -i $2 -p 3232 --auth='$PASS' -f ~/ota/$(basename "$BIN") -r"
    else
      python3 "$ESPOTA" -i "$2" -p 3232 --auth="$PASS" -f "$BIN" -r
    fi
    exit ;;
esac
PORT="${2:-$(arduino-cli board list 2>/dev/null | awk '/ESP32 Family Device/{print $1; exit}')}"
[ -n "$PORT" ] || { echo "no ESP32 USB port found (arduino-cli board list)"; exit 1; }
pkill -f "arduino-cli monitor -p $PORT" 2>/dev/null && sleep 1 || true
arduino-cli compile --upload "$SKETCH" -p "$PORT"
