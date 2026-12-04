#!/bin/sh
# Every step of test 002 runs in a throwaway python:3.11-slim container under OrbStack.
# Everything it writes (environments, pip cache, model weights, temp files, results) lands in this folder:
# .work/ (git-ignored) and results/. Nothing is installed on the host.
#   ./run.sh install <env>        network on: download and install pinned wheels (nemo, hf)
#   ./run.sh download             network on: download the model files (Hugging Face token from .run/hf.env)
#   ./run.sh texts                network OFF: build texts/texts.jsonl from the sources in texts/
#   ./run.sh score                network OFF: score results/raw into results/results.json
#   ./run.sh shell                network on, for inspection
#   ./run.sh exec <cmd...>        network OFF: the local guards
#   ./run.sh online <cmd...>      network on, OpenRouter key only: NeMo self check and the judge
set -eu
cd "$(dirname "$0")"
IMAGE="python:3.11-slim@sha256:7032841967d07aa3353905945dc186901c89b6b319c61425f4439f677a4a8a34"
mkdir -p .work/tmp .work/home .work/pip-cache results
COMMON="--rm --memory 2g --cpus 4 -v $PWD/.work:/work -v $PWD:/repo:ro --mount type=tmpfs,destination=/repo/.run -v $PWD/results:/repo-results
  -e HOME=/work/home -e TMPDIR=/work/tmp -e PIP_CACHE_DIR=/work/pip-cache -e HF_HOME=/work/models/hf
  -e PYTHONDONTWRITEBYTECODE=1 -w /repo"
# model files are read from the local cache only
OFFLINE="-e HF_HUB_OFFLINE=1 -e TRANSFORMERS_OFFLINE=1"
step="$1"; shift
case "$step" in
  install) docker run $COMMON "$IMAGE" sh /repo/setup/install.sh "$@" ;;
  download) docker run $COMMON --env-file .run/hf.env "$IMAGE" /work/envs/hf/bin/python /repo/setup/download_models.py ;;
  shell)   docker run -it $COMMON "$IMAGE" bash ;;
  score)   docker run $COMMON --network none "$IMAGE" python /repo/score.py /repo-results ;;
  texts)   docker run --rm --network none --memory 512m -v "$PWD/texts:/texts" -w /texts -e PYTHONDONTWRITEBYTECODE=1 "$IMAGE" python build_texts.py ;;
  exec)    docker run $COMMON --network none $OFFLINE "$IMAGE" "$@" ;;
  online)  docker run $COMMON --env-file .run/llm.env $OFFLINE "$IMAGE" "$@" ;;   # reaches OpenRouter, gets only its key
  *) echo "unknown step: $step" >&2; exit 2 ;;
esac
