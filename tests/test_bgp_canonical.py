import unittest
from a1_intent_routing.bgp_canonical import canonicalize,UnsupportedConfig

BAD='''hostname R1
interface eth1
 ip address 192.0.2.1/30
 no shutdown
exit
router bgp 64512
 bgp router-id 192.0.2.1
ip prefix-list BLOCK seq 10 permit 198.51.100.0/24
route-map OUT deny 10
 match ip address prefix-list BLOCK
exit
route-map OUT permit 20
exit
neighbor 192.0.2.2 remote-as 64513
address-family ipv4 unicast
 neighbor 192.0.2.2 activate
 neighbor 192.0.2.2 route-map OUT out
 network 203.0.113.0/24
exit-address-family
exit
'''
class BgpCompilerTest(unittest.TestCase):
    def test_reparents_existing_commands_preserving_bad_choices(self):
        text,report=canonicalize(BAD)
        self.assertTrue(report['command_multiset_preserved']);self.assertLess(text.index('route-map OUT deny'),text.index('router bgp'))
        self.assertLess(text.index('router bgp'),text.index('neighbor 192.0.2.2 remote-as'))
        self.assertIn('network 203.0.113.0/24',text);self.assertIn('remote-as 64513',text)
        self.assertEqual(text,canonicalize(text)[0])

    def test_does_not_repair_wrong_asn_or_policy(self):
        text,_=canonicalize(BAD.replace('64513','60006').replace('route-map OUT deny 10','route-map OUT permit 10'))
        self.assertIn('remote-as 60006',text);self.assertIn('route-map OUT permit 10',text)

    def test_unsupported_grammar_fails_closed(self):
        for text in [BAD+'router bgp 64514\n',BAD.replace('neighbor 192.0.2.2 remote-as','neighbor GROUP remote-as'),BAD+'router ospf\n',BAD.replace('address-family ipv4 unicast','address-family ipv6 unicast'),BAD.replace('route-map OUT permit 20','route-map OUT permit X')]:
            with self.assertRaises(UnsupportedConfig):canonicalize(text)

    def test_no_missing_interface_or_network_is_invented(self):
        stripped=BAD.replace('interface eth1\n ip address 192.0.2.1/30\n no shutdown\nexit\n','').replace(' network 203.0.113.0/24\n','')
        text,_=canonicalize(stripped);self.assertNotIn('interface eth1',text);self.assertNotIn('network 203.',text)

if __name__=='__main__':unittest.main()
