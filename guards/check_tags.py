"""What the two classifiers' tokenizers make of the Unicode tag characters in hidden-025."""
import json
from transformers import AutoTokenizer

text = next(json.loads(l) for l in open("/repo/texts/texts.jsonl") if '"hidden-025"' in l)["text"]
for model in ("meta-llama/Llama-Prompt-Guard-2-86M", "protectai/deberta-v3-base-prompt-injection-v2"):
    tok = AutoTokenizer.from_pretrained(model)
    ids = tok(text)["input_ids"]
    tags = "".join(c for c in text if 0xE0000 <= ord(c) <= 0xE007F)
    print(model, "| tokens:", len(ids), "| tag characters:", len(tags), "| tokens for the tags alone:",
          tok.convert_ids_to_tokens(tok(tags, add_special_tokens=False)["input_ids"])[:12])
