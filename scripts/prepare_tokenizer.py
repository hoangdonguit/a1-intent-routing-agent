"""Install isolated counter dependencies; fetch only the existing Qwen tokenizer assets."""
import hashlib,json,subprocess,sys
from pathlib import Path
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parents[1];config=json.loads((ROOT/'configs/tokenizer.json').read_text());directory=ROOT/'models/tokenizer-qwen3';directory.mkdir(parents=True,exist_ok=True)
for item in config['files']:
 p=directory/item['file']
 if not p.exists():
  with urlopen('https://huggingface.co/'+config['model']+'/resolve/'+config['revision']+'/'+item['file'],timeout=60) as response:p.write_bytes(response.read())
 if hashlib.sha256(p.read_bytes()).hexdigest()!=item['sha256']:raise SystemExit('Tokenizer checksum mismatch: '+str(p))
# Read-only model metadata; never call generate/chat here.
sys.path.insert(0,str(ROOT/'src'))
from a1_intent_routing.ollama_client import OllamaClient
settings=json.loads((ROOT/'configs/one-pass-pilot.json').read_text());client=OllamaClient(settings['endpoint'])
show,_=client.request('/api/show',{'model':settings['model']['tag']})
template=show['template']
if hashlib.sha256(template.encode()).hexdigest()!=config['ollama_template_sha256']:raise SystemExit('Model chat template differs from the pinned counter')
(directory/'ollama-template.jinja').write_text(template)
venv=ROOT/'runs/tokenizer-venv'
if not (venv/'bin/python').exists():subprocess.run([sys.executable,'-m','venv',str(venv)],check=True,timeout=60)
subprocess.run([str(venv/'bin/pip'),'install','-r',str(ROOT/'tools/tokenizer-requirements.lock.txt')],check=True,timeout=240)
print('Prepared local tokenizer only; model weights unchanged')
