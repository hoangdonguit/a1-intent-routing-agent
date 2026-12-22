"""Power-loss diagnostic continuation must not discard observed responses."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import probe_generation_timeout as probe


class ContinuationTests(unittest.TestCase):
    def test_orphan_response_blocks_reissue_instead_of_discarding_model_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp);directory=parent/'case';directory.mkdir()
            request=directory/'request.json';request.write_text('{}')
            branch={'label':'case','parent_request_sha256':hashlib.sha256(request.read_bytes()).hexdigest()}
            (directory/'raw-response.json').write_text(json.dumps({'done':True,'message':{'content':'observed'}}))
            with self.assertRaisesRegex(RuntimeError,'ungraded response'):
                probe.parent_observation(parent,branch)

    def test_changed_request_is_not_accepted_as_a_continuation(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp);directory=parent/'case';directory.mkdir()
            (directory/'request.json').write_text('{"changed":true}')
            with self.assertRaisesRegex(AssertionError,'request drift'):
                probe.parent_observation(parent,{'label':'case','parent_request_sha256':'frozen'})
