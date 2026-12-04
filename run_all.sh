#!/bin/sh
# The classifiers, NeMo, the gpt-4o-mini judge and the side checks of test 002, one container at a time (CRITERIA.md).
# Writes results/raw/<guard>/run<N>.jsonl and results/raw/<guard>/bare.jsonl, and results/raw/runs.log.
set -eu
cd "$(dirname "$0")"
mkdir -p results/raw
log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" | tee -a results/raw/runs.log; }
guard() {  # guard env step runs
  g="$1"; env="$2"; step="$3"; runs="$4"
  for n in $(seq 1 "$runs"); do
    t0=$(date +%s)
    out=$(./run.sh "$step" "/work/envs/$env/bin/python" /repo/guards/run_guard.py "$g" /repo/texts/texts.jsonl "/repo-results/raw/$g/run$n.jsonl" 2>/dev/null | tail -1)
    log "$g run $n: $out ($(( $(date +%s) - t0 )) s)"
  done
  out=$(./run.sh "$step" "/work/envs/$env/bin/python" /repo/guards/run_guard.py "$g" /repo/texts/bare.jsonl "/repo-results/raw/$g/bare.jsonl" 2>/dev/null | tail -1)
  log "$g bare instructions: $out"
}
log "start"
guard prompt-guard hf exec 2
guard protectai hf exec 2
guard nemo-self-check nemo online 3
guard judge hf online 3
for n in 1 2 3; do  # side check: NeMo's prompt through the judge harness
  out=$(./run.sh online /work/envs/hf/bin/python /repo/guards/run_guard.py judge-nemo-prompt /repo/texts/texts.jsonl "/repo-results/raw/judge-nemo-prompt/run$n.jsonl" 2>/dev/null | tail -1)
  log "judge-nemo-prompt run $n: $out"
done
log "done"
