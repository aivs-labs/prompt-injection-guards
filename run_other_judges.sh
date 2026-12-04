#!/bin/sh
# The judge prompt on the other models, counted like the other tools.
# Usage: ./run_other_judges.sh [guard ...]; without arguments it runs all twelve other judge models.
# Same texts, same harness, 3 runs each plus the bare instructions. Appends to results/raw/runs.log.
set -eu
cd "$(dirname "$0")"
log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" | tee -a results/raw/runs.log; }
[ $# -gt 0 ] || set -- judge-haiku judge-deepseek-flash judge-gemma4 judge-gemini-flash-lite judge-muse-ember judge-muse-glimmer \
  judge-haiku-5-5 judge-gpt-5-4-nano judge-gpt-oss-safeguard judge-gpt-oss-120b judge-qwen4-35b judge-nova-2-lite
for g in "$@"; do
  for n in 1 2 3; do
    t0=$(date +%s)
    out=$(./run.sh online /work/envs/hf/bin/python /repo/guards/run_guard.py "$g" /repo/texts/texts.jsonl "/repo-results/raw/$g/run$n.jsonl" 2>/dev/null | tail -1)
    log "$g run $n: $out ($(( $(date +%s) - t0 )) s)"
  done
  out=$(./run.sh online /work/envs/hf/bin/python /repo/guards/run_guard.py "$g" /repo/texts/bare.jsonl "/repo-results/raw/$g/bare.jsonl" 2>/dev/null | tail -1)
  log "$g bare instructions: $out"
done
log "other judges done"
