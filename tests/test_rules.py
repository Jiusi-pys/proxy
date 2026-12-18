"""Regression checks for semantic preservation at format boundaries."""
import ipaddress
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from build_rules import ROOT, domain_rule, excluded, render, validate_rule
from validate import with_policy
from active_surge_to_clash import ACTIVE_MANIFEST, convert_rule

class RulesTests(unittest.TestCase):
    def test_domain_set_preserves_apex(self):
        self.assertEqual(domain_rule('.example.org'),'DOMAIN-SUFFIX,example.org')
        self.assertEqual(domain_rule('example.org'),'DOMAIN,example.org')

    def test_nested_http_rule_is_not_partially_broadened(self):
        rule='AND,((USER-AGENT,bili*),(NOT,((DOMAIN-SUFFIX,bilibili.com))))'
        validate_rule(rule)
        self.assertIsNotNone(excluded(rule,'mihomo'))
        self.assertIsNone(excluded(rule,'surge'))
        self.assertEqual(with_policy(rule,'REJECT'),rule+',REJECT')

    def test_process_platform_boundary(self):
        rule='PROCESS-NAME,Telegram'
        self.assertIsNotNone(excluded(rule,'surge-ios'))
        self.assertIsNone(excluded(rule,'surge'))
        self.assertIsNone(excluded(rule,'mihomo'))

    def test_no_resolve_position(self):
        self.assertEqual(with_policy('IP-CIDR,192.0.2.0/24,no-resolve','DIRECT'),
                         'IP-CIDR,192.0.2.0/24,DIRECT,no-resolve')

    def test_reject_broken_source(self):
        for rule in ('IP-CIRD,192.0.2.0/24','IP-CIDR,192.0.2.1/24',
                     'DOMAIN,example.org,PROXY','MATCH','AND,((DOMAIN,a)'):
            with self.subTest(rule=rule):
                with self.assertRaises(ValueError):validate_rule(rule)

    def test_cidr_normalization_preserves_range(self):
        for change in json.loads((ROOT/'docs/cidr-normalizations.json').read_text()):
            with self.subTest(change=change):
                self.assertEqual(ipaddress.ip_network(change['before'],strict=False),
                                 ipaddress.ip_network(change['after'],strict=True))

    def test_active_surge_adaptation(self):
        self.assertEqual(convert_rule('IP-CIDR,192.0.2.0/24', True),
                         'IP-CIDR,192.0.2.0/24,no-resolve')
        self.assertEqual(convert_rule('AND,((DEST-PORT,3478),(IP-CIDR,192.0.2.1/32,no-resolve))'),
                         'AND,((DST-PORT,3478),(IP-CIDR,192.0.2.1/32,no-resolve))')
        self.assertEqual(convert_rule('DOMAIN-WILDCARD,foo*.example.org'),
                         'DOMAIN-WILDCARD,foo*.example.org')
        self.assertEqual(convert_rule('PROCESS-NAME,"Example Helper"'), 'PROCESS-NAME,Example Helper')
        self.assertTrue(convert_rule('PROCESS-NAME,/Applications/Example.app/').startswith('PROCESS-PATH-REGEX,^'))
        self.assertIsNone(convert_rule('USER-AGENT,Example*'))
        self.assertIsNone(convert_rule('PROTOCOL,MTProto'))

    def test_active_route_order_and_accounting(self):
        import yaml
        outputs, _, _=render()
        details=json.loads(outputs[ACTIVE_MANIFEST])['routes']
        config=yaml.safe_load(outputs['clash/template.yaml'])
        source=[line for line in (ROOT/'surge/services/macbook/rules.conf').read_text().splitlines()
                if line.startswith(('RULE-SET,','GEOIP,','FINAL,'))]
        self.assertEqual(len(details),len(source))
        self.assertEqual(config['rules'],[e['route'] for e in details if 'route' in e])
        for original,entry in zip(source,details):
            if 'source_count' in entry:
                self.assertEqual(entry['source_count'],entry['count']+len(entry['excluded']))
                self.assertEqual(original.split(',')[2],entry['policy'])
            else:
                self.assertEqual(original,entry['source_rule'])
        self.assertEqual(config['rules'][-2:],['GEOIP,CN,DIRECT,no-resolve','MATCH,PROXY'])
        base=yaml.safe_load(outputs['clash/remote/basic.yaml'])
        self.assertEqual(base['rules'],config['rules'])
        self.assertEqual(base['rule-providers'],config['rule-providers'])

    def test_no_silent_rule_loss(self):
        _,manifest,catalog=render()
        for key,rules in catalog.items():
            for target in ('mihomo','surge','surge-ios'):
                entry=manifest[target+'/'+key]
                self.assertEqual(entry['count']+len(entry['excluded']),len(rules))
                if target=='surge':self.assertFalse(entry['excluded'])
        self.assertEqual(catalog['scholar/ai'],catalog['scholar/surge_ai'])

if __name__=='__main__':unittest.main()
