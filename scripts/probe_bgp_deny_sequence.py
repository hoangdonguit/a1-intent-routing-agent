"""Real FRR/BF check of equivalent export-deny route-map controls. No model."""
import argparse
from pathlib import Path
import re
from dev_remediation_pilot import ROOT,read,save,sha,check_candidate
from a1_intent_routing.run_lock import acquire


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    with acquire(ROOT):
        a.out.mkdir(parents=True,exist_ok=False);rows=[]
        for cid in ('dev_ebgp_prefix_01','dev_ebgp_prefix_02'):
            case=ROOT/next(e['path'] for e in read(ROOT/'data/benchmark/manifest.json')['entries'] if e['case_id']==cid and e['split']=='dev')
            directory=a.out/cid/'configs';directory.mkdir(parents=True)
            for source in sorted((case/'reference').glob('*.conf')):
                text=source.read_text()
                denied=re.findall(r'^ip prefix-list EXPORT seq \d+ deny (\S+)\s*$',text,re.M)
                text=re.sub(r'^ip prefix-list EXPORT[^\n]*\n','',text,flags=re.M)
                text=re.sub(r'^route-map EXPORT[^\n]*\n.*?^exit\s*\n','',text,flags=re.M|re.S)
                lines=[f'ip prefix-list BLOCKED seq {10+i*10} permit {prefix}\n' for i,prefix in enumerate(denied)]
                if denied:lines+=['route-map EXPORT deny 10\n match ip address prefix-list BLOCKED\nexit\n']
                lines+=['route-map EXPORT permit 20\nexit\n']
                (directory/source.name).write_text(''.join(lines)+text)
            result=check_candidate(cid,directory,a.out/cid/'verification')
            tools={r['tool']:r['status'] for r in result['reports']}
            row={'case_id':cid,'tool_statuses':tools,'offline_controls_pass':all(tools.get(t)=='pass' for t in ('syntax_checker','protocol_scope','batfish_verifier')),'result':str(a.out/cid/'verification/result.json'),'config_sha256':{p.name:sha(p) for p in directory.glob('*.conf')}}
            rows.append(row);save(a.out/'progress.json',rows);print(row,flush=True)
        save(a.out/'summary.json',{'scope':'2 independent reference controls transformed to equivalent export-deny sequence; no model payload/reference leakage, no lab run; not full pass','records':rows,'all_offline_controls_pass':len(rows)==2 and all(r['offline_controls_pass'] for r in rows)})


if __name__=='__main__':main()
