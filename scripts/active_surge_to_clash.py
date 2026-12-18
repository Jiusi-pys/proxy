"""Derive the active Mihomo routing profile from the public Surge service fragment."""
import hashlib
import json
from pathlib import Path
import re
import yaml

ACTIVE_SOURCE = 'surge/services/macbook/rules.conf'
ACTIVE_MANIFEST = 'rules/generated/active-clash-manifest.json'
ACTIVE_GROUPS = ['US', 'SOCIAL', 'AI', 'NOTION', 'PROXY', 'NETFLIX', 'PLAYSTATION']


def convert_rule(rule, no_resolve=False):
    # Keep a complete logical rule or omit it; never widen a partial match.
    if rule.startswith(('USER-AGENT,', 'URL-REGEX,', 'PROTOCOL,')):
        return None
    if rule.startswith('AND,'):
        match = re.fullmatch(r'AND,\(\((DEST-PORT,\d+)\),\((IP-CIDR6?,[^()]+)\)\)', rule)
        if not match:
            raise ValueError(f'Unrecognized logical rule: {rule}')
        address = convert_rule(match[2], no_resolve)
        return f'AND,(({match[1].replace("DEST-PORT,", "DST-PORT,")}),({address}))'
    kind, value, *options = rule.split(',')
    if kind == 'PROCESS-NAME':
        value = value.strip('"')
        if value.startswith('/') and value.endswith('/'):
            # Surge's trailing slash denotes a process path prefix, not a name.
            return 'PROCESS-PATH-REGEX,^' + re.escape(value) + '.*$'
    if kind in ('IP-CIDR', 'IP-CIDR6', 'IP-ASN'):
        if no_resolve and 'no-resolve' not in options:
            options.append('no-resolve')
    elif kind not in ('DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD',
                      'DOMAIN-WILDCARD', 'PROCESS-NAME'):
        raise ValueError(f'Unhandled rule type: {rule}')
    return ','.join([kind, value, *options])


def render_active(root, remote, generic_outputs):
    outputs, providers, rules, details = {}, {}, [], []
    source = root / ACTIVE_SOURCE
    for line in source.read_text().splitlines():
        if not line or line.startswith(('#', '[')):
            continue
        kind, value, policy, *options = line.split(',') if not line.startswith('FINAL,') else ['FINAL', '', *line.split(',')[1:]]
        if kind == 'RULE-SET' and value.startswith(remote):
            rel = value[len(remote):]
            data = generic_outputs.get(rel)
            if data is None:
                data = (root / rel).read_text()
            name = 'active_' + Path(rel).stem.replace('-', '_')
            if name in providers:
                raise ValueError(f'Duplicate active provider: {name}')
            kept, excluded = [], []
            original = [s.strip() for s in data.splitlines() if s.strip() and not s.startswith('#')]
            for rule in original:
                result = convert_rule(rule, 'no-resolve' in options)
                if result is None:
                    excluded.append({'rule': rule, 'reason': 'No equivalent Mihomo routing rule'})
                else:
                    kept.append(result)
            out = f'rules/generated/mihomo/active/{name}.list'
            entry = {'source':rel, 'sha256':hashlib.sha256(data.encode()).hexdigest(),
                     'policy':policy, 'source_options':options, 'source_count':len(original),
                     'count':len(kept), 'excluded':excluded}
            if 'extended-matching' in options:
                entry['limitation'] = 'Surge extended-matching has no per-rule-set Mihomo equivalent; hostname matching retained'
            if kept:
                outputs[out] = '\n'.join(['# Generated from '+rel, *kept])+'\n'
                providers[name] = {'type':'http','behavior':'classical','format':'text','url':remote+out,
                                   'path':f'./providers/{name}.list','interval':86400}
                rules.append(f'RULE-SET,{name},{policy}')
                entry.update({'provider':name,'output':out,'route':rules[-1]})
            details.append(entry)
        elif kind == 'RULE-SET' and value == 'SYSTEM':
            details.append({'source_rule':line,'reason':'Surge built-in SYSTEM membership is not a portable rule set'})
        elif kind == 'GEOIP':
            rules.append(line)
            details.append({'source_rule':line,'route':line})
        elif kind == 'FINAL':
            rules.append(f'MATCH,{policy}')
            details.append({'source_rule':line,'route':rules[-1],
                            'limitation':'Surge dns-failed option has no exact Mihomo equivalent'})
        else:
            raise ValueError(f'Unrecognized active route: {line}')
    if rules[-1] != 'MATCH,PROXY':
        raise ValueError('Unexpected active fallback')
    groups = [{'name':name,'type':'select','proxies':['US' if name in ('AI','NOTION','SOCIAL') else 'REJECT']}
              for name in ACTIVE_GROUPS]
    config = {'mixed-port':7893,'allow-lan':False,'mode':'rule','log-level':'info','tun':{'enable':False},
              'proxy-groups':groups,'rule-providers':providers,'rules':rules}
    outputs['clash/template.yaml'] = (
        '# Generated from '+ACTIVE_SOURCE+'; add private nodes before use.\n'
        '# REJECT is an explicit placeholder; no subscription credentials are published.\n'
        + yaml.safe_dump(config, sort_keys=False, allow_unicode=True))
    outputs[ACTIVE_MANIFEST] = json.dumps({'source':ACTIVE_SOURCE,'routes':details},ensure_ascii=False,indent=2)+'\n'
    return outputs, config, details
