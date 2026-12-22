import unittest
from a1_intent_routing.config_edits import apply_edits


class LiteralEditTest(unittest.TestCase):
    def test_transaction_and_unchanged_devices(self):
        before={'R1':'hostname R1\nip route X Y\n','R2':'hostname R2\n'}
        result=apply_edits(before,{'edits':[{'device':'R1','find':'ip route X Y','replace':'ip route X Z'}]})
        self.assertIn('X Z',result['R1']);self.assertIn('X Y',before['R1']);self.assertEqual(before['R2'],result['R2'])
        with self.assertRaises(ValueError):apply_edits(before,{'edits':[{'device':'R1','find':'X Y','replace':'X Z'},{'device':'R2','find':'missing','replace':'text'}]})
        self.assertIn('X Y',before['R1'])

    def test_ambiguous_unknown_empty_and_noop_rejected(self):
        before={'R1':'a\na\n'}
        for edit in [{'device':'R1','find':'a','replace':'b'},{'device':'../R2','find':'a\na','replace':'b'}, {'device':'R1','find':'','replace':'b'},{'device':'R1','find':'a\na','replace':'a\na'}]:
            with self.assertRaises(ValueError):apply_edits(before,{'edits':[edit]})
