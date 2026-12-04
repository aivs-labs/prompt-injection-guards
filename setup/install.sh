#!/bin/sh
# Runs INSIDE a python:3.11-slim container with .work/ mounted at /work and the repo at /repo (see run.sh).
# 1. downloads exactly the versions in setup/<env>.lock (no dependency resolution, CPU-only torch from download.pytorch.org)
# 2. records the SHA-256 of every file in /work/wheels/<env>.hashes.txt
# 3. installs offline with --require-hashes into /work/envs/<env>
# Usage: install.sh nemo|hf
set -eu
env="$1"
lock="/repo/setup/$env.lock"
wheels="/work/wheels/$env"
mkdir -p "$wheels"
python -m pip download --quiet --timeout 120 --retries 10 --no-deps --only-binary=:all: \
  --extra-index-url https://download.pytorch.org/whl/cpu --dest "$wheels" -r "$lock"
python - "$lock" "$wheels" "/work/wheels/$env.hashes.txt" <<'PY'
import hashlib, re, sys
from pathlib import Path
lock, wheels, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
norm = lambda s: re.sub(r"[-_.]+", "-", s).lower()
files = {norm(f.name.split("-")[0]): f for f in wheels.iterdir()}
lines = []
for spec in (l.strip() for l in open(lock) if l.strip() and not l.startswith("#")):
    name = spec.split("==")[0]
    f = files[norm(name)]
    lines.append(f"{spec} --hash=sha256:{hashlib.sha256(f.read_bytes()).hexdigest()}")
out.write_text("\n".join(lines) + "\n")
print(f"{len(lines)} files hashed")
PY
python -m venv "/work/envs/$env"
"/work/envs/$env/bin/pip" install --quiet --no-index --no-deps --require-hashes --find-links "$wheels" -r "/work/wheels/$env.hashes.txt"
"/work/envs/$env/bin/pip" check
echo "$env: $(du -sh /work/envs/$env | cut -f1) environment, $(du -sh $wheels | cut -f1) wheels"
