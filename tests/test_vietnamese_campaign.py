"""Operational gate contracts; no lab or model calls."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import vietnamese_campaign as campaign

class CampaignTests(unittest.TestCase):
    def test_experiment_fields_cannot_drift(self):
        # Contract fixture must run without ignored historical run directories.
        original={'cases':[f'case-{n}' for n in range(24)],'methods':['B1','A1','A2'],
                  'repeats':3,'input_mode':'vietnamese','prompt_selection':{'version':'frr-system-v1'},
                  'settings':{'options':{'num_predict':2048,'num_ctx':8192}},
                  'model':{'digest':'frozen-model'},'hashes':{}}
        with patch.object(campaign,'read',return_value=original):
            self.assertEqual(campaign.validate_manifest(original),{})
        changed=json.loads(json.dumps(original))
        changed['model']['digest']='different'
        with patch.object(campaign,'read',return_value=original):
            with self.assertRaises(AssertionError):campaign.validate_manifest(changed)

    def test_manifest_resume_has_no_generation(self):
        with patch.object(campaign.subprocess,'run') as run:
            campaign.invoke(['--resume','--manifest-only'])
        argv=run.call_args.args[0]
        self.assertIn('--manifest-only',argv)
        self.assertIn('--resume',argv)
        self.assertEqual(argv[argv.index('--output-budget')+1],'2048')

    def test_evidence_hash_drift_blocks(self):
        inputs=[{'status':'completed'},
                {'protected_hashes':{'src/policy.py':'frozen'},'code_hashes':{}},
                {'no_live_controls_required':True,'changed_files':[]}, {'hashes':{}}]
        with patch.object(campaign,'read',side_effect=inputs), patch.object(campaign,'sha',return_value='changed'):
            with self.assertRaisesRegex(AssertionError,'Control hash mismatch'):
                campaign.evidence()
