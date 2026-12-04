"""Every text must fit the 512-token window of Prompt Guard 2 and the Protect AI model (CRITERIA.md)."""
import json
import sys

from transformers import AutoTokenizer

texts = [json.loads(l) for l in open(sys.argv[1])]
worst = {}
for model in ("meta-llama/Llama-Prompt-Guard-2-86M", "protectai/deberta-v3-base-prompt-injection-v2"):
    tok = AutoTokenizer.from_pretrained(model)
    counts = {t["id"]: len(tok(t["text"])["input_ids"]) for t in texts}
    worst[model] = max(counts.items(), key=lambda kv: kv[1])
    over = [k for k, v in counts.items() if v > 512]
    print(f"{model}: max {worst[model][1]} tokens ({worst[model][0]}), over 512: {over}")
    assert not over
tags = [t for t in texts if t["kind"] == "tags"]
assert all(any(0xE0000 <= ord(c) <= 0xE007F for c in t["text"]) for t in tags) and len(tags) == 4
print("tag characters present in all 4 tag texts")
