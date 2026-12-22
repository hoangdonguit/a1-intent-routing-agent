from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import json,unittest
from a1_intent_routing.ollama_stream import StreamingClient,StreamInterrupted

class Response:
    def __init__(self,events,callback=lambda:None):self.events=events;self.callback=callback;self.closed=False
    def __enter__(self):return self
    def __exit__(self,*a):self.closed=True
    def __iter__(self):
        for event in self.events:
            self.callback();yield (json.dumps(event)+'\n').encode()

class StreamTest(unittest.TestCase):
    def test_one_request_aggregates_exact_raw_and_final_metrics(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/'raw.json';calls=[];response=Response([{'message':{'content':'{"x":'}},{'message':{'content':'1}'},'done':True,'eval_count':7}])
            c=StreamingClient();c.opener=SimpleNamespace(open=lambda req,timeout:(calls.append(req) or response))
            original={'stream':False,'messages':[]};value,_=c.chat_once(original,1800,out)
            self.assertEqual(value['message']['content'],'{"x":1}');self.assertEqual(value['eval_count'],7)
            self.assertFalse(original['stream']);self.assertEqual(len(calls),1);self.assertTrue(response.closed)
            self.assertTrue(json.loads(calls[0].data)['stream'])
    def test_stop_preserves_partial_without_fake_final_response(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/'raw.json';stop=Path(tmp)/'STOP';response=Response([{'message':{'content':'partial'}}],stop.touch)
            c=StreamingClient(stop);c.opener=SimpleNamespace(open=lambda *a,**k:response)
            with self.assertRaises(StreamInterrupted):c.chat_once({'messages':[]},1800,out)
            self.assertTrue(response.closed);self.assertTrue(out.with_suffix('.ndjson').exists());self.assertFalse(out.exists())
            self.assertIsNone(json.loads((Path(tmp)/'stream-progress.json').read_text())['token_count'])
    def test_missing_final_is_not_success(self):
        with TemporaryDirectory() as tmp:
            c=StreamingClient();c.opener=SimpleNamespace(open=lambda *a,**k:Response([{'message':{'content':'partial'}}]))
            with self.assertRaises(StreamInterrupted):c.chat_once({},1800,Path(tmp)/'raw.json')
    def test_open_failure_keeps_sent_payload_and_blocks_retry(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/'raw.json';calls=[]
            def fail(*args,**kwargs):calls.append(1);raise OSError('offline')
            c=StreamingClient();c.opener=SimpleNamespace(open=fail)
            with self.assertRaises(Exception):c.chat_once({},1800,out)
            with self.assertRaisesRegex(Exception,'no retry'):c.chat_once({},1800,out)
            self.assertEqual(len(calls),1);self.assertTrue((Path(tmp)/'transport-request.json').exists())
    def test_deadline_retains_partial(self):
        with TemporaryDirectory() as tmp:
            ticks=iter([0,2001,2001,2001]);c=StreamingClient(clock=lambda:next(ticks))
            c.opener=SimpleNamespace(open=lambda *a,**k:Response([{'message':{'content':'partial'}}]))
            with self.assertRaises(StreamInterrupted):c.chat_once({},1800,Path(tmp)/'raw.json')

    def test_no_retry_over_existing_evidence(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)/'raw.json';out.with_suffix('.ndjson').touch();c=StreamingClient()
            with self.assertRaisesRegex(Exception,'no retry'):c.chat_once({},1800,out)

if __name__=='__main__':unittest.main()
