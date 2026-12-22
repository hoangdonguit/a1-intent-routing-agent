"""Local one-request streaming transport with durable partial evidence.

No retries. Stop/deadline close the response; callers retain interruption.
Chunk count is not a token metric. Only final API metadata are token metrics.
"""
from copy import deepcopy
import json,time
from pathlib import Path
from urllib.request import Request
from .ollama_client import OllamaClient,LocalAPIError

class StreamInterrupted(LocalAPIError):pass

class StreamingClient(OllamaClient):
    def __init__(self,stop_file=None,clock=time.monotonic):
        super().__init__();self.stop_file=Path(stop_file) if stop_file else None;self.clock=clock

    def chat_once(self,payload,timeout,raw_path):
        raw_path=Path(raw_path);events=raw_path.with_suffix('.ndjson');progress=raw_path.with_name('stream-progress.json')
        sent=raw_path.with_name('transport-request.json')
        if events.exists() or raw_path.exists() or sent.exists():raise LocalAPIError('Preserve existing stream; no retry')
        wire=deepcopy(payload);wire['stream']=True;started=self.clock();parts=[];chunks=0;final=None
        with sent.open('x') as file:file.write(json.dumps(wire,ensure_ascii=False,indent=2)+'\n')
        req=Request(self.endpoint+'/api/chat',data=json.dumps(wire,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
        def interrupted(reason):
            progress.write_text(json.dumps({'status':'interrupted','reason':reason,'chunks_received':chunks,
                'elapsed_seconds':self.clock()-started,'token_count':None,'partial_evidence':str(events)},indent=2)+'\n')
        try:
            # Technical idle timeout, separate from total generation deadline.
            with self.opener.open(req,timeout=60) as response,events.open('x') as log:
                for line in response:
                    if not line.strip():continue
                    log.write(line.decode());log.flush();event=json.loads(line)
                    chunks+=1;parts.append(event.get('message',{}).get('content',''))
                    if event.get('error'):raise LocalAPIError(str(event['error']))
                    progress.write_text(json.dumps({'status':'generating','chunks_received':chunks,'token_count':None,
                        'elapsed_seconds':self.clock()-started},indent=2)+'\n')
                    if event.get('done') is True:final=event;break
                    if self.stop_file and self.stop_file.exists():raise StreamInterrupted('Operator stop during generation')
                    if self.clock()-started>timeout:raise StreamInterrupted('Total generation deadline exceeded')
            if final is None:raise StreamInterrupted('Stream ended without final metadata')
            final=deepcopy(final);final['message']=dict(final.get('message',{}),content=''.join(parts))
            raw_path.write_text(json.dumps(final,ensure_ascii=False,indent=2)+'\n')
            progress.write_text(json.dumps({'status':'completed','chunks_received':chunks,'elapsed_seconds':self.clock()-started,
                'output_tokens':final.get('eval_count')},indent=2)+'\n')
            return final,self.clock()-started
        except Exception as exc:
            interrupted(str(exc))
            if isinstance(exc,LocalAPIError):raise
            raise LocalAPIError(str(exc)) from exc
