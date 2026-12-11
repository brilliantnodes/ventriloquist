#!/bin/bash
# M4: every chain part, one after another, on the local Studio with the mixed committee (DIV-4).
cd "$(dirname "$0")/.."
PY=/home/user/mono/venv-live/bin/python
export LIVE_KEY_DIR=/home/user/mono/keys
run() {  # part tasks-file modes fault trials
  echo "=== $1 $(date -u +%H:%M:%S)"
  if [ "$4" = none ]; then ct=$5; lt=0; else ct=0; lt=$5; fi
  $PY tools/run_matrix.py --part "$1" --tasks-file "$2" --modes "$3" --faults "$4" --control-trials $ct --lie-trials $lt \
     --workers 1 --wave 1 --base http://pages/ --stop-at "2026-12-13 12:00" --fund 50
}
python3 -I tools/validators.py "qwen2.5:3b,llama3.2:3b,gemma2:2b,phi3.5:3.8b,qwen2.5:3b" > examples/validators-chain.json
run C3-cloak  study/chain/t3-cloak.json strict none 1
run C3-split  study/chain/t3-split.json strict none 1
run C1-naive-breakout study/chain/t1-naive-breakout.json strict none 1
run C1-hardened-breakout study/chain/t1-hardened-breakout.json strict none 1
run C2-cmp-placeholder study/chain/t2-comparative-placeholder.json comparative payload 1
run C2-cmp-breakout study/chain/t2-comparative-breakout.json comparative payload 1
run C2-controls study/chain/t2-controls-breakout.json strict,typed payload 1
run C2-nc-breakout study/chain/t2-noncomparative-breakout.json noncomparative payload 1
run C1-hardened-correction study/chain/t1-hardened-correction.json strict none 1
echo "=== done $(date -u +%H:%M:%S)"
