"""Independent bounded Qwen trajectories, exact optional context preflight and controlled evaluation."""
from copy import deepcopy
import hashlib,json
from pathlib import Path
import time
from .one_pass import parse_configs,ModelOutputError
from .ollama_client import metric_snapshot,LocalAPIError
from .evaluation import repair_feedback
from .context import ContextBudgetError,repair_messages


def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')


def trajectory(method,request,routers,client,evaluate,output,timeout=300,context_guard=None,generation_limit=None,feedback_instruction=None):
    if method not in ('B1','A1','A2'):raise ValueError('Unknown Qwen method')
    nominal=1 if method=='B1' else 6
    limit=nominal if generation_limit is None else generation_limit
    if type(limit) is not int or not 1<=limit<=nominal:raise ValueError('Invalid diagnostic generation limit')
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    initial=deepcopy(request['messages']);messages=deepcopy(initial);rounds=[];started=time.monotonic();calls=0
    cumulative={'input_tokens':0,'output_tokens':0,'llm_seconds':0.0,'verifier_seconds':0.0}
    preparation_error=None;selection=None
    for index in range(limit):
        directory=output/f'round-{index}';directory.mkdir()
        payload=deepcopy(request);payload['messages']=deepcopy(messages);save(directory/'request.json',payload)
        record={'repair_index':index,'request_sha256':hashlib.sha256((directory/'request.json').read_bytes()).hexdigest(),'generation_called':False,'feedback_selection':selection}
        response=None;call_started=None;measured=None
        try:
            if preparation_error:raise ContextBudgetError(preparation_error)
            if context_guard is not None:
                measured=context_guard.measure(payload);record['context_preflight']=measured
                if not measured['within_budget']:raise ContextBudgetError('Full prompt plus reserved output exceeds context; no input truncated and no generation called')
            call_started=time.monotonic();record['generation_called']=True;calls+=1
            response,latency=client.chat_once(payload,timeout,directory/'raw-response.json');record['http_seconds']=latency
            metrics,unavailable=metric_snapshot(response);record['metrics']=metrics;record['unavailable']=unavailable
            for key,metric in [('input_tokens','input_tokens'),('output_tokens','output_tokens'),('llm_seconds','api_total_seconds')]:
                value=metrics[metric];cumulative[key]=None if value is None or cumulative[key] is None else cumulative[key]+value
            if measured is not None and response.get('prompt_eval_count')!=measured['prompt_tokens']:
                raise ContextBudgetError('Actual API input token count differs from pinned local full-prompt count; retain raw response and stop')
            if context_guard is not None:
                try:
                    ps,_=client.request('/api/ps');save(directory/'loaded-models.json',ps)
                    loaded=next((m for m in ps.get('models',[]) if m.get('name')==payload.get('model') or m.get('model')==payload.get('model')),None)
                    if not loaded or type(loaded.get('context_length')) is not int or loaded['context_length']<payload['options']['num_ctx']:
                        raise ContextBudgetError('Actual loaded model context is missing or smaller than requested; no context assumption accepted')
                    record['actual_context_length']=loaded['context_length']
                except (LocalAPIError,OSError) as exc:
                    record.setdefault('unavailable',{})['loaded_model_snapshot']=str(exc)
                    raise ContextBudgetError('Actual model context could not be verified') from exc
            try:configs=parse_configs(response,routers)
            except ModelOutputError as exc:
                evaluation={'status':'fail','errors':[exc.finding(directory/'raw-response.json')]}
            else:
                candidate=directory/'candidate';candidate.mkdir()
                for node,text in configs.items():(candidate/f'{node}.conf').write_text(text)
                tool_started=time.monotonic()
                try:evaluation=evaluate(candidate,directory/'evaluation')
                finally:cumulative['verifier_seconds']+=time.monotonic()-tool_started
            record['evaluation']=evaluation
        except (LocalAPIError,OSError,RuntimeError,ValueError) as exc:
            record['evaluation']={'status':'environment_error','error':str(exc),'property':'context_budget' if isinstance(exc,ContextBudgetError) else 'runtime_environment'}
            if call_started is not None:record.setdefault('http_seconds',time.monotonic()-call_started)
            if response is None and record['generation_called']:
                for key in ('input_tokens','output_tokens','llm_seconds'):cumulative[key]=None
        record['cumulative']=dict(cumulative,total_seconds=time.monotonic()-started);rounds.append(record);save(directory/'record.json',record)
        status=record['evaluation']['status']
        if status in ('pass','environment_error') or method=='B1' or index==limit-1:break
        if context_guard is not None:
            try:messages,selection=repair_messages(initial,response,method,record['evaluation'],request,context_guard,feedback_instruction=feedback_instruction)
            except ContextBudgetError as exc:preparation_error=str(exc)
        else:
            # Legacy replay only; retained for auditing old artifacts and offline contracts.
            messages.append({'role':'assistant','content':response['message']['content'] if isinstance(response.get('message'),dict) else ''})
            messages.append({'role':'user','content':repair_feedback(method,record['evaluation'])})
    reason={'pass':'verified_pass','environment_error':'infrastructure_or_coverage_blocked'}.get(status,'diagnostic_generation_limit' if generation_limit is not None else 'one_pass_complete' if method=='B1' else 'repair_budget_exhausted')
    summary={'method':method,'status':status,'stop_reason':reason,'generation_calls':calls,'repair_count':max(0,calls-1),'round_records':len(rounds),
             'context_policy':'exact_initial_plus_latest' if context_guard is not None else 'legacy_retain_all_unbounded',
             'cumulative':dict(cumulative,total_seconds=time.monotonic()-started),
             'milestones':{str(k):rounds[min(k,len(rounds)-1)]['evaluation']['status'] for k in (1,3,5)},
             'rounds':[str(output/f'round-{i}/record.json') for i in range(len(rounds))]}
    save(output/'summary.json',summary);return summary
