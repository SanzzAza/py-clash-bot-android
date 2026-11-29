#!/bin/bash
# setup-termux.sh — bootstrap py-clash-bot on an Android phone via Termux.
#
# Run this once from Termux after cloning the repo. It installs the Python build
# tools, the Android platform-tools (adb), and the bot's headless-Android deps.
# Usage:
#   pkg install -y git
#   git clone https://github.com/pyclashbot/py-clash-bot.git
#   cd py-clash-bot
#   bash android/setup-termux.sh
set -euo pipefail

echo "==> Updating Termux packages"
pkg update -y && pkg upgrade -y

echo "==> Installing build/runtime tools"
pkg install -y python python-pip git wget clang libcrypt libjpeg-turbo \
    libpng zlib ffmpeg ndk-sysroot make binutils

echo "==> Installing Android platform-tools (adb)"
pkg install -y android-tools

echo "==> Upgrading pip"
python -m pip install --upgrade pip wheel setuptools

echo "==> Installing py-clash-bot (android extra)"
# Install into the user site so we don't need root. The 'android' extra drops
# pymemuc/ttkbootstrap/pypresence, which are Windows/GUI-only.
pip install --user -e ".[android]"

echo
echo "==> Done. Next steps:"
echo "   1. Enable 'Wireless debugging' (or USB debugging) in"
echo "      Settings > Developer options."
echo "   2. Pair/connect adb to THIS phone (see android/README.md)."
echo "   3. Launch Clash Royale, finish the tutorial, set language to English,"
echo "      and leave it on the main menu."
echo "   4. Start the bot with: bash android/run_bot.sh"
