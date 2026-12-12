#!/usr/bin/env bash
# Renders the full LED package at native screen resolution. Usage: bash led/build_all.sh [concept ids...]
set -u
cd "$(dirname "$0")/.."
OUT=out/LED/LOLFEST_LED_PACKAGE
declare -A NAME=(
  [L1]=01_MAIN_LOGO_LOOPS/LOGO01_MONOLITH_CINEMATIC_3D [L2]=01_MAIN_LOGO_LOOPS/LOGO02_ALLOY_METALLIC [L3]=01_MAIN_LOGO_LOOPS/LOGO03_CARNIVAL_FESTIVAL_BURST
  [L4]=01_MAIN_LOGO_LOOPS/LOGO04_STARDUST_PARTICLES [L5]=01_MAIN_LOGO_LOOPS/LOGO05_TYPE_ENGINE_KINETIC [L6]=01_MAIN_LOGO_LOOPS/LOGO06_ECLIPSE_IMMERSIVE
  [W1]=02_WIZKID_FEATURES/WIZKID01_ICONIC [W2]=02_WIZKID_FEATURES/WIZKID02_SUPERSTAR [W3]=02_WIZKID_FEATURES/WIZKID03_AFROBEATS [W4]=02_WIZKID_FEATURES/WIZKID04_HEADLINER
  [F01]=04_FESTIVAL_LOOPS/FEST01_LETS_GO_KINETIC_TYPE [F02]=04_FESTIVAL_LOOPS/FEST02_FRAME_TUNNEL_3D [F03]=04_FESTIVAL_LOOPS/FEST03_FEEL_THE_ENERGY_PARTICLES
  [F04]=04_FESTIVAL_LOOPS/FEST04_NO_LIMITS_NEON [F05]=04_FESTIVAL_LOOPS/FEST05_ONE_EXPERIENCE_LIQUID [F06]=04_FESTIVAL_LOOPS/FEST06_THE_MOVEMENT_GEOMETRIC
  [F07]=04_FESTIVAL_LOOPS/FEST07_ABUJA_AFRICAN_PATTERN [F08]=04_FESTIVAL_LOOPS/FEST08_LIVE_OUT_LOUD_DISTORTION [F09]=04_FESTIVAL_LOOPS/FEST09_LOL_LIGHT_CHASE
  [F10]=04_FESTIVAL_LOOPS/FEST10_STAGE_EQUALIZER )
jobs_list=()
if [ $# -gt 0 ]; then jobs_list=("$@"); else
  jobs_list=(L1 L2 L3 L4 L5 L6 W1 W2 W3 W4 F01 F02 F03 F04 F05 F06 F07 F08 F09 F10 wizkid $(node -e "console.log(Object.keys(require('./led/talent.json')).join(' '))")); fi
run() {
  local id=$1
  if [ -n "${NAME[$id]:-}" ]; then local d=$OUT/${NAME[$id]}; node led/render.mjs "$id" "$d" "$(basename "$d")" --scale 1
  else local up; up=$(node -e "const t=require('./led/talent.json');console.log(((t[process.argv[1]]||process.argv[1]).toUpperCase()).replace(/[^A-Z0-9]+/g,'_'))" "$id"); local d=$OUT/03_TALENT_WALK_ONS/TALENT_$up; node led/render.mjs TALENT "$d" "TALENT_$up" "$id" --scale 1; fi
}
export -f run; export OUT
N=0; for id in "${jobs_list[@]}"; do run "$id" 2>&1 | tr '\r' '\n' | grep -E "done|ERROR|Error" & N=$((N+1)); if [ $((N % 2)) -eq 0 ]; then wait; fi; done; wait
echo ALL DONE
