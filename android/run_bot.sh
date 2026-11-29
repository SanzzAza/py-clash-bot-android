#!/bin/bash
# run_bot.sh — launch py-clash-bot headless on Android (Termux).
#
# Reads the adb serial from android/adb_serial.txt (created by connect-adb.sh),
# or from $ADB_SERIAL. Defaults to 127.0.0.1:5555.
#
# Pass extra flags through, e.g.:
#   bash android/run_bot.sh --no-classic-1v1 --record-fights
set -euo pipefail

cd "$(dirname "$0")/.."

SERIAL_FILE="android/adb_serial.txt"
SERIAL="${ADB_SERIAL:-}"
if [ -z "$SERIAL" ] && [ -f "$SERIAL_FILE" ]; then
    SERIAL="$(cat "$SERIAL_FILE")"
fi
SERIAL="${SERIAL:-127.0.0.1:5555}"

echo "==> Using adb serial: $SERIAL"
echo "==> Make sure Clash Royale is on the main menu (English) before starting."
sleep 2

# Locate adb: prefer the Termux one, then PATH.
ADB_BIN="$(command -v adb || true)"
ADB_ARG=()
if [ -n "$ADB_BIN" ]; then
    ADB_ARG=(--adb-path "$ADB_BIN")
fi

exec python -m pyclashbot.headless \
    --emulator android \
    --adb-serial "$SERIAL" \
    "${ADB_ARG[@]}" \
    "$@"
