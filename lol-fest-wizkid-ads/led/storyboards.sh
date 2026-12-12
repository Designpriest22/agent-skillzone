#!/usr/bin/env bash
# Keyframe storyboards (six frames per animation, full stage pixel map) -> out/LED/LOLFEST_LED_PACKAGE/05_STORYBOARDS
set -eu
cd "$(dirname "$0")/.."
OUT=out/LED/LOLFEST_LED_PACKAGE/05_STORYBOARDS; TMP=out/LED/_frames; mkdir -p "$OUT" "$TMP"
for c in L1 L2 L3 L4 L5 L6 W1 W2 W3 W4 F01 F02 F03 F04 F05 F06 F07 F08 F09 F10; do node led/stills.mjs $c $TMP 0.8,2.5,4.5,7.5,10.5,13.5; done
for s in wizkid $(node -e "console.log(Object.keys(require('./led/talent.json')).join(' '))"); do node led/stills.mjs TALENT $TMP 0.8,1.6,2.4,4,6,9 $s; done
python3 led/storyboard_sheets.py "$TMP" "$OUT"
