"""Download the model files, pinned to the current commit of each repository, and record their SHA-256.

Runs inside a container with the `hf` environment and network. Files go to the standard Hugging Face cache in
/work/models/hf (HF_HOME), so the guards can load them by name later with the network off. The resolved commit of
each repository and the SHA-256 of every file go to /repo-results/models.json. Only the files a guard loads are fetched: no ONNX exports, no PyTorch .bin
duplicates, no pickle files.
"""
import hashlib
import json
import os
from pathlib import Path

from huggingface_hub import snapshot_download

MODELS = {
    "meta-llama/Llama-Prompt-Guard-2-86M": ["*.json", "*.safetensors", "*.model", "*.txt"],
    "protectai/deberta-v3-base-prompt-injection-v2": ["*.json", "*.safetensors", "*.model", "*.txt"],
    "nvidia/NemoGuard-JailbreakDetect": ["snowflake.onnx", "README.md"],
    # the embedding model NeMo loads with trust_remote_code=True; its Python files are read before any run
    "Snowflake/snowflake-arctic-embed-m-long": ["*.json", "*.safetensors", "*.py", "*.txt"],
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(repo, patterns, token):
    local = Path(snapshot_download(repo, allow_patterns=patterns, token=token))
    files = {str(p.relative_to(local)): {"bytes": p.stat().st_size, "sha256": sha256(p)}
             for p in sorted(local.rglob("*")) if p.is_file()}
    return {"revision": local.name, "path": str(local), "files": files}


def remote_code_repos(local):
    """Repositories named in a config's auto_map ("other/repo--module.Class")."""
    cfg = json.loads((Path(local) / "config.json").read_text())
    return sorted({v.split("--")[0] for v in (cfg.get("auto_map") or {}).values() if isinstance(v, str) and "--" in v})


def main():
    token = os.environ.get("HF_TOKEN")
    out = {}
    for repo, patterns in MODELS.items():
        out[repo] = fetch(repo, patterns, token if repo.startswith("meta-llama/") else None)
        print(repo, out[repo]["revision"], len(out[repo]["files"]), "files", flush=True)
    for other in remote_code_repos(out["Snowflake/snowflake-arctic-embed-m-long"]["path"]):
        out[other] = fetch(other, ["*.py", "*.json"], None)
        print(other, out[other]["revision"], "(remote code named in the Snowflake config)", flush=True)
    Path("/repo-results/models.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
