"""Public-input prompt construction and strict one-pass output contracts.

This module never reads an oracle, reference solution, or evaluator feedback.
"""
from dataclasses import asdict
import json
from pathlib import Path

from .contracts import CaseInput, Topology

SYSTEM_PROMPT = (Path(__file__).resolve().parents[2] / 'prompts/frr-system-v1.txt').read_text()


class ModelOutputError(ValueError):
    def __init__(self, message, *, device=None, category='output_contract', line=None, statement=None):
        super().__init__(message)
        self.device = device
        self.category = category
        self.line = line
        self.statement = statement

    def finding(self, evidence):
        # Keep the original message for audits; expose location separately to A2.
        observed = {'category': self.category, 'message': str(self)}
        if self.line is not None:
            observed.update(line=self.line, statement=self.statement)
        return {'device': self.device, 'property': 'model_output',
                'expected': 'complete JSON router configs containing allowed FRR configuration statements',
                'observed': observed, 'evidence': [str(evidence)],
                'tool': 'output_parser', 'status': 'fail'}


def unique_json(text):
    def pairs(items):
        result={}
        for key,value in items:
            if key in result: raise ModelOutputError(f'Duplicate JSON key: {key}')
            result[key]=value
        return result
    return json.loads(text,object_pairs_hook=pairs)


def load_public_case(root,case_id):
    """Read exactly public input/topology and base files. Never traverse solution/oracles."""
    if case_id not in ('dev_static_01','dev_ospf_01','dev_path_regression_01'):
        raise ValueError('Pilot is restricted to three explicit development cases')
    path=Path(root)/'data/dev'/f'{case_id}.input.json'
    raw=unique_json(path.read_text())
    topology=Topology.from_dict(unique_json((path.parent/raw['topology']).read_text()))
    case=CaseInput.from_dict(raw,topology)
    base={n.name:(Path(root)/'reference_configs'/case_id/'base'/f'{n.name}.conf').read_text()
          for n in topology.nodes if n.kind=='router'}
    return case,topology,base


def build_request(case,topology,base,settings):
    routers=sorted(n.name for n in topology.nodes if n.kind=='router')
    if set(base)!=set(routers): raise ValueError('Incomplete allowed base configs')
    # Strip provenance comments; they are not part of the operational input.
    clean={n:'\n'.join(line for line in base[n].splitlines() if not line.lstrip().startswith('!'))+'\n' for n in routers}
    public={'case_id':case.case_id,'task_group':case.task_group,'intent':case.intent,
            'constraints':[asdict(c) for c in case.constraints],
            'routing_requirements':[asdict(c) for c in case.routing_requirements],
            'topology':asdict(topology),'base_configs':clean}
    schema={'type':'object','properties':{'configs':{'type':'object','properties':{n:{'type':'string'} for n in routers},
            'required':routers,'additionalProperties':False}},'required':['configs'],'additionalProperties':False}
    return {'model':settings['model']['tag'], 'messages':[{'role':'system','content':SYSTEM_PROMPT},
            {'role':'user','content':json.dumps(public,ensure_ascii=False,separators=(',',':'))}],
            'format':schema,'stream':False,'think':settings['think'],'options':settings['options'],'keep_alive':settings['keep_alive']}


def parse_configs(response,routers):
    if response.get('done') is not True or response.get('done_reason')!='stop':
        raise ModelOutputError(f'Incomplete/truncated generation: done={response.get("done")}, reason={response.get("done_reason")}')
    message=response.get('message')
    if not isinstance(message,dict) or not isinstance(message.get('content'),str):
        raise ModelOutputError('Missing assistant message.content')
    try: output=unique_json(message['content'])
    except (ValueError,TypeError) as exc: raise ModelOutputError(f'Output JSON parse failed: {exc}') from exc
    if not isinstance(output,dict) or set(output)!={'configs'} or not isinstance(output['configs'],dict):
        raise ModelOutputError('Expected only a configs object')
    configs=output['configs']
    if set(configs)!=set(routers): raise ModelOutputError('Expected exactly the topology router names')
    # This is an execution policy, NOT evidence of FRR syntax validity.
    # Exclude operational shell/exec/do commands before any FRR interpreter sees text.
    configuration_words={'hostname','service','frr','log','interface','ip','no','router','ospf','network',
                         'passive-interface','exit','end','line','description','distance','timers',
                         'maximum-paths','redistribute','default-information','bfd','neighbor','address-family',
                         'exit-address-family','bgp','route-map','match','set','area'}
    for node,text in configs.items():
        if not isinstance(text,str) or not text.strip() or '\x00' in text or len(text)>262144:
            raise ModelOutputError(f'{node}: invalid config text', device=node)
        for number,line in enumerate(text.splitlines(), 1):
            line=line.strip()
            if not line or line.startswith('!'): continue
            words=line.split()
            if words[0]=='router' and (len(words)<2 or words[1] not in ('ospf','bgp')):
                raise ModelOutputError(f'{node}: routing protocol outside project scope',
                                       device=node, category='protocol_scope', line=number, statement=line)
            if words[0] not in configuration_words:
                raise ModelOutputError(f'{node}: statement outside allowed configuration policy: {line.split()[0]}',
                                       device=node, category='execution_policy', line=number, statement=line)
    return configs
