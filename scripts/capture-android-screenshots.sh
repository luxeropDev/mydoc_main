#!/usr/bin/env bash
set -euo pipefail

# Helper script to capture real Android screenshots via adb into assets/screenshots/android/
# Usage: ./scripts/capture-android-screenshots.sh <screen-name>
# Example: ./scripts/capture-android-screenshots.sh patient-home

SCREEN_NAME="${1:-}"
OUT_DIR="$(cd "$(dirname "$0")/.." && pwd)/assets/screenshots/android"

if [[ -z "$SCREEN_NAME" ]]; then
  echo "Usage: $0 <screen-name>"
  echo "Recommended names:"
  echo "  Patient: patient-home, branch-selection, service-selection, doctor-selection,"
  echo "           booking-flow, booking-confirmation, patient-history, smart-visit, smart-visit-summary"
  echo "  Doctor:  doctor-dashboard, doctor-schedule, patient-card, smart-visit-brief,"
  echo "           protocol-editor, protocol-preview"
  exit 1
fi

if ! command -v adb >/dev/null 2>&1; then
  echo "Error: adb is not installed or not in PATH."
  exit 1
fi

DEVICE_COUNT=$(adb devices | awk 'NR>1 && $2=="device" {count++} END {print count+0}')
if [[ "$DEVICE_COUNT" -eq 0 ]]; then
  echo "Error: No connected Android device or running emulator found (adb devices is empty)."
  echo "Connect an Android device with USB debugging enabled or start an Android Emulator first."
  exit 1
fi

mkdir -p "$OUT_DIR"
OUT_FILE="${OUT_DIR}/${SCREEN_NAME}.png"
adb shell screencap -p /sdcard/mydoc_capture.png >/dev/null
adb pull /sdcard/mydoc_capture.png "$OUT_FILE" >/dev/null
adb shell rm -f /sdcard/mydoc_capture.png >/dev/null
echo "Saved real Android screenshot to: $OUT_FILE"
