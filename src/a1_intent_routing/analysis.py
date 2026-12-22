"""Paired differences, resampling cases within task group, retaining all repeats."""
import random
import statistics


def paired_bootstrap(records,left,right,samples=10000,seed=539):
    groups={};seen=set();modes={r['input_mode'] for r in records}
    if len(modes)!=1:raise ValueError('Analyze each input mode separately')
    for r in records:
        key=(r['case_id'],r['repeat'],r['method'])
        if key in seen:raise ValueError('Duplicate trial; do not silently choose retries')
        seen.add(key)
        groups.setdefault(r['task_group'],{}).setdefault(r['case_id'],{}).setdefault(r['method'],{})[r['repeat']]=r['status']
    clusters={};denominators={'paired_cases':0,'paired_trials':0,'environment_or_unsupported_trials':0};case_deltas={}
    unscorable={'environment_error','unsupported','solver_timeout','adapter_error','verification_pending'}
    for group,cases in groups.items():
        clusters[group]=[]
        for cid,methods in cases.items():
            if left not in methods or right not in methods:raise ValueError('Missing paired method for '+cid)
            if set(methods[left])!=set(methods[right]):raise ValueError('Missing paired repeat for '+cid)
            values=[]
            for repeat,lstatus in methods[left].items():
                rstatus=methods[right][repeat]
                if lstatus in unscorable or rstatus in unscorable:
                    denominators['environment_or_unsupported_trials']+=1;continue
                values.append(int(lstatus=='pass')-int(rstatus=='pass'))
            if values:
                delta=statistics.mean(values);clusters[group].append(delta);case_deltas[cid]=delta
                denominators['paired_cases']+=1;denominators['paired_trials']+=len(values)
    if not case_deltas:raise ValueError('No scoreable case pairs')
    rng=random.Random(seed);draws=[]
    for _ in range(samples):
        sampled=[rng.choice(vals) for vals in clusters.values() for _ in range(len(vals))]
        draws.append(statistics.mean(sampled))
    draws.sort()
    return {'comparison':left+'-'+right,'input_mode':next(iter(modes)),'mean_difference':statistics.mean(case_deltas.values()),
      'ci95':[draws[int(.025*(samples-1))],draws[int(.975*(samples-1))]],'bootstrap_unit':'case within task_group; all repeats retained',
      'samples':samples,'seed':seed,'denominators':denominators,'better':sum(x>0 for x in case_deltas.values()),
      'equal':sum(x==0 for x in case_deltas.values()),'worse':sum(x<0 for x in case_deltas.values())}
