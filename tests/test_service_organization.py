"""Ensure service extraction cannot reorder exceptions or spread rule options."""
import sys
from fnmatch import fnmatchcase
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from organize_active_surge import build

class OrganizationTests(unittest.TestCase):
    def test_service_grouping_preserves_other_sections(self):
        source='[General]\nloglevel = notify\n[Rule]\nDOMAIN-SUFFIX,openai.com,SCHOLAR,extended-matching\nDOMAIN-SUFFIX,chatgpt.com,SCHOLAR,extended-matching\nFINAL,PROXY,dns-failed\n[Host]\nlocalhost = 127.0.0.1\n'
        result,files,report=build(source,'services')
        self.assertEqual(report['organized_rules'],2)
        self.assertIn('RULE-SET,services/openai.list,SCHOLAR,extended-matching',result)
        self.assertIn('DOMAIN-SUFFIX,chatgpt.com',files['openai.list'])
        self.assertTrue(result.endswith('[Host]\nlocalhost = 127.0.0.1\n'))

    def test_noncontiguous_service_is_not_moved(self):
        source='[Rule]\nDOMAIN,gemini.google.com,SCHOLAR,extended-matching\nDOMAIN-SUFFIX,openai.com,SCHOLAR,extended-matching\nDOMAIN-WILDCARD,*-aiplatform.googleapis.com,SCHOLAR,extended-matching\nFINAL,PROXY\n'
        result,files,_=build(source,'services')
        self.assertLess(result.index('gemini.list'),result.index('openai.list'))
        self.assertLess(result.index('openai.list'),result.index('gemini-part02.list'))
        self.assertEqual(len(files),3)

    def test_different_flags_are_separate(self):
        source='[Rule]\nDOMAIN-SUFFIX,openai.com,SCHOLAR,extended-matching\nDOMAIN-SUFFIX,chatgpt.com,SCHOLAR\nFINAL,PROXY\n'
        _,files,report=build(source,'services')
        self.assertEqual(len(files),2)
        self.assertEqual(report['lists'][0]['options'],['extended-matching'])
        self.assertEqual(report['lists'][1]['options'],[])

    def test_service_dns_matches_routing_scope(self):
        directory = Path(__file__).resolve().parents[1] / 'surge/services/macbook'
        entries = (directory / 'service-dns.dconf').read_text().splitlines()
        self.assertEqual(entries[0], '[Host]')
        mappings = [line.split(' = ', 1) for line in entries if ' = ' in line]
        services_by_resolver = {
            'cloudflare-dns.com': ('x-grok', 'youtube'),
            '1.1.1.1': ('tiktok', 'instagram'),
        }
        for resolver, services in services_by_resolver.items():
            target = 'server:https://' + resolver + '/dns-query'
            expected = set()
            for service in services:
                for line in (directory / (service + '.list')).read_text().splitlines():
                    if not line or line.startswith(('#', 'USER-AGENT,')):
                        continue
                    kind, host = line.split(',')
                    self.assertIn(kind, ('DOMAIN', 'DOMAIN-SUFFIX'))
                    expected.add(host)
                    if kind == 'DOMAIN-SUFFIX':
                        expected.add('*.' + host)
            self.assertCountEqual([pattern for pattern, value in mappings if value == target], expected)
            # A broader earlier Host mapping must not divert the root or a subdomain.
            for pattern in expected:
                hostname = pattern.replace('*.', 'dns-check.')
                first = next(value for key, value in mappings if fnmatchcase(hostname, key))
                self.assertEqual(first, target, hostname)

    def test_shared_service_routes_precede_broader_rules(self):
        directory = Path(__file__).resolve().parents[1] / 'surge/services/macbook'
        rows = (directory / 'rules.conf').read_text().splitlines()
        routes = {}
        for index, row in enumerate(rows):
            if row.startswith('RULE-SET,'):
                _, source, policy, *_ = row.split(',')
                routes[Path(source).name] = (index, policy)
        for service in ('openai', 'anthropic', 'telegram', 'telegram-ip', 'openai-voice'):
            index, policy = routes[service + '.list']
            self.assertEqual(policy, 'PROXY' if service in ('telegram', 'telegram-ip') else 'AI')
            self.assertLess(index, routes['china-tld.list'][0])
        for service in ('tiktok', 'instagram', 'social-apps-mac'):
            index, policy = routes[service + '.list']
            self.assertEqual(policy, 'SOCIAL')
            for broader in ('proxy-apps-mac', 'bytedance-api', 'china-tld'):
                self.assertLess(index, routes[broader + '.list'][0])
            if service != 'social-apps-mac':
                self.assertIn('extended-matching', rows[index].split(',')[3:])
        dns_index, dns_policy = routes['dns-overseas-part02.list']
        self.assertEqual(dns_policy, 'SOCIAL')
        self.assertIn('no-resolve', rows[dns_index].split(',')[3:])
        self.assertIn('IP-CIDR,1.1.1.1/32', (directory / 'dns-overseas-part02.list').read_text().splitlines())
        self.assertLess(dns_index, routes['local-network.list'][0])
        self.assertLess(routes['openai.list'][0], routes['apple.list'][0])
        self.assertLess(routes['weread.list'][0], routes['tencent.list'][0])
        for service in ('meituan', 'eastmoney', 'apple-store-music', 'weread', 'exam-prep'):
            self.assertEqual(routes[service + '.list'][1], 'DIRECT')

    def test_social_processes_and_domain_boundaries(self):
        directory = Path(__file__).resolve().parents[1] / 'surge/services/macbook'
        apps = (directory / 'social-apps-mac.list').read_text().splitlines()
        other_apps = (directory / 'proxy-apps-mac.list').read_text().splitlines()
        for name in ('TikTok', 'Instagram'):
            process = 'PROCESS-NAME,/Applications/' + name + '.app/'
            self.assertIn(process, apps)
            self.assertNotIn(process, other_apps)
        self.assertIn('PROCESS-NAME,/Applications/Telegram.app/', other_apps)

        dns_rows = (directory / 'service-dns.dconf').read_text().splitlines()
        patterns = [row.split(' = ', 1)[0] for row in dns_rows
                    if row.endswith(' = server:https://1.1.1.1/dns-query')]
        for host in ('instagram.com', 'i.instagram.com', 'scontent.cdninstagram.com',
                     'tiktok.com', 'v16.tiktokcdn.com', 'p16-tiktokcdn-com.akamaized.net'):
            self.assertTrue(any(fnmatchcase(host, pattern) for pattern in patterns), host)
        for host in ('notinstagram.com', 'not-tiktok.com', 'www.doubao.com',
                     'other.akamaized.net', 'x.p16-tiktokcdn-com.akamaized.net'):
            self.assertFalse(any(fnmatchcase(host, pattern) for pattern in patterns), host)

    def test_bank_and_siri_exceptions_precede_generic_policies(self):
        directory = Path(__file__).resolve().parents[1] / 'surge/services/macbook'
        rows = (directory / 'rules.conf').read_text().splitlines()
        def route(name, policy):
            return next(i for i, line in enumerate(rows) if f'/{name}.list,{policy},' in line
                        or line.endswith(f'/{name}.list,{policy}'))

        for name in ('cn-banks', 'government-services', 'cn-bank-gov-ip'):
            self.assertLess(route(name, 'DIRECT'), route('proxy-apps-mac', 'PROXY'))
        self.assertLess(route('apple-siri-ai', 'AI'), route('apple', 'DIRECT'))
        self.assertLess(route('youtube', 'PROXY'), route('google', 'PROXY'))

    def test_unknown_service_fails_closed(self):
        with self.assertRaisesRegex(ValueError,'Unclassified'):
            build('[Rule]\nDOMAIN,unknown-service.test,PROXY\nFINAL,PROXY\n','services')

if __name__=='__main__':unittest.main()
