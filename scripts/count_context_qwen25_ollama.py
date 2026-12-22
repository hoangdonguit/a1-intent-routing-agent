"""Pinned text-only Ollama collation counter; never generates."""
import hashlib
import json
from pathlib import Path
import sys
from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from a1_intent_routing.qwen25_ollama_template import render, VERSION

config = json.loads((ROOT / 'configs/tokenizer-qwen25-7b.json').read_text())
directory = ROOT / 'models/tokenizer-qwen25-7b'
for item in config['files']:
    if hashlib.sha256((directory / item['file']).read_bytes()).hexdigest() != item['sha256']:
        raise SystemExit('Tokenizer file changed')
tokenizer = Tokenizer.from_file(str(directory / 'tokenizer.json'))
if tokenizer.truncation is not None:
    raise SystemExit('Tokenizer truncation enabled')
text = render(json.load(sys.stdin)['messages'])
print(json.dumps({'prompt_tokens': len(tokenizer.encode(text, add_special_tokens=False).ids),
                  'rendered_sha256': hashlib.sha256(text.encode()).hexdigest(),
                  'version': VERSION, 'tokenizer_revision': config['revision']}))
