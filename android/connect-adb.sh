#!/bin/bash
# connect-adb.sh — connect adb to the phone this bot runs on.
#
# On Android 11+ the supported path is 'Wireless debugging' (no USB cable needed):
#   Settings > Developer options > Wireless debugging > enable.
# Then 'Pair device with pairing code' gives a PORT+IP and a CODE; the real
# debugging endpoint is a separate PORT shown on the same screen.
#
# If you prefer USB: enable 'USB debugging' and connect the phone to a PC, then
# `adb tcpip 5555` from the PC, disconnect, and use the TCP branch below.
#
# This script auto-detects the wireless-debugging endpoint and falls back to
# localhost:5555. It writes the chosen serial to android/adb_serial.txt so
# run_bot.sh can pick it up.
set -euo pipefail

SERIAL_FILE="$(dirname "$0")/adb_serial.txt"

# Make sure adb server is up.
adb start-server >/dev/null 2>&1 || true

# Try the well-known local TCP endpoint first (works for both USB-tcpip and
# wireless debugging on many devices).
if adb connect 127.0.0.1:5555 >/dev/null 2>&1; then
    if adb -s 127.0.0.1:5555 get-state 2>/dev/null | grep -q device; then
        echo "127.0.0.1:5555" > "$SERIAL_FILE"
        echo "Connected via 127.0.0.1:5555"
        exit 0
    fi
fi

# Otherwise, prompt the user for the wireless-debugging IP:PORT they see in
# Settings > Developer options > Wireless debugging.
echo "Could not auto-connect on 127.0.0.1:5555."
echo "Open Settings > Developer options > Wireless debugging and read the"
echo "IP:PORT shown at the top (the debugging endpoint, not the pairing one)."
read -r -p "Wireless debugging IP:PORT (e.g. 192.168.1.20:41451): " EP
if [ -z "${EP:-}" ]; then
    echo "No endpoint provided. Aborting." >&2
    exit 1
fi

if adb connect "$EP" >/dev/null 2>&1; then
    if adb -s "$EP" get-state 2>/dev/null | grep -q device; then
        echo "$EP" > "$SERIAL_FILE"
        echo "Connected via $EP"
        exit 0
    fi
fi

echo "Failed to connect to $EP. Check the address and that the device is authorized." >&2
exit 1
