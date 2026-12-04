#!/bin/bash
cd "$(dirname "$0")"
export NODE_PATH=$(npm root -g)
run(){ read -r sc fmt out name <<< "$1"; [ -s "$out" ] && exit 0; node render.js "$sc" "$fmt" "$out" "$name" >/dev/null 2>&1 && echo "OK $out" || echo "FAIL $out"; }
export -f run
cat jobs.txt | xargs -P 4 -I{} bash -c 'run "{}"'
echo ALLDONE
