import unittest
from a1_intent_routing import bgp_object_7b as p
from a1_intent_routing.unified_bgp_inline_v6 import OPTIONS
class ModelProfileTest(unittest.TestCase):
    def test_complete_pinned_profile(self):
        for name in ('VERSION','MODEL','MODEL_DIGEST','OPTIONS','view','validation_errors'):self.assertTrue(hasattr(p,name))
        self.assertEqual(len(p.MODEL_DIGEST),64);self.assertEqual(p.OPTIONS,dict(OPTIONS,num_predict=1536))
if __name__=='__main__':unittest.main()
