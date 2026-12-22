"""Exact local no-tools Qwen2.5 context count, pinned independently of Qwen3."""
import hashlib,json,sys
from pathlib import Path
from jinja2 import Environment
from tokenizers import Tokenizer
ROOT=Path(__file__).resolve().parents[1]
config=json.loads((ROOT/'configs/tokenizer-qwen25-7b.json').read_text());directory=ROOT/'models/tokenizer-qwen25-7b'
for item in config['files']:
 if hashlib.sha256((directory/item['file']).read_bytes()).hexdigest()!=item['sha256']:raise SystemExit('Tokenizer hash mismatch')
request=json.load(sys.stdin);messages=request['messages']
if any(m['role'] not in ('system','user','assistant') for m in messages):raise SystemExit('Only text chat roles calibrated')
settings=json.loads((directory/'tokenizer_config.json').read_text());template=settings['chat_template']
rendered=Environment().from_string(template).render(messages=messages,tools=None,add_generation_prompt=True)
tokenizer=Tokenizer.from_file(str(directory/'tokenizer.json'))
if tokenizer.truncation is not None:raise SystemExit('Tokenizer truncation enabled')
print(json.dumps({'prompt_tokens':len(tokenizer.encode(rendered,add_special_tokens=False).ids),'rendered_sha256':hashlib.sha256(rendered.encode()).hexdigest(),'tokenizer_revision':config['revision'],'template_sha256':hashlib.sha256(template.encode()).hexdigest()}))
