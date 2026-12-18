#!/usr/bin/env python3
"""Generate deterministic client-specific rules and profiles from existing sources."""
import argparse
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import sys
import yaml
from active_surge_to_clash import render_active

ROOT = Path(__file__).resolve().parents[1]
REMOTE = 'https://raw.githubusercontent.com/Jiusi-pys/proxy/refs/heads/jiusi/'
GROUPS = ['PROXY', 'NETFLIX', 'DISNEY', 'HBOMAX', 'SCHOLAR', 'MATCH']
# Preserve the original conversion order, excluding only the duplicate Twitch entry.
ROUTES = [
    ('ad/ad', 'REJECT'), ('ad/ad2', 'REJECT'),
    ('china/exam_prep', 'DIRECT'), ('scholar/ai', 'SCHOLAR'),
    ('stream/netflix', 'NETFLIX'), ('stream/disney', 'DISNEY'),
    ('stream/hbomax', 'HBOMAX'), ('scholar/google', 'PROXY'),
    ('global/github', 'PROXY'), ('global/twitch', 'PROXY'),
    ('global/tiktok', 'SCHOLAR'), ('global/youtube', 'PROXY'),
    ('china/bilibili_pcdn', 'REJECT'), ('china/bilibili', 'DIRECT'), ('china/wechat', 'DIRECT'),
    ('china/direct', 'DIRECT'),
]
SIMPLE = {'DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD', 'IP-CIDR', 'IP-CIDR6',
          'IP-ASN', 'PROCESS-NAME', 'USER-AGENT', 'URL-REGEX'}


def split_top(value):
    """Split commas at nesting depth zero, preserving logical subexpressions."""
    parts, start, depth = [], 0, 0
    for i, char in enumerate(value):
        if char == '(':
            depth += 1
        elif char == ')':
            depth -= 1
            if depth < 0:
                raise ValueError(f'Unbalanced rule: {value}')
        elif char == ',' and depth == 0:
            parts.append(value[start:i]); start = i + 1
    if depth:
        raise ValueError(f'Unbalanced rule: {value}')
    return parts + [value[start:]]


def validate_rule(rule):
    parts = split_top(rule)
    kind = parts[0]
    if kind in {'AND', 'OR', 'NOT'}:
        if len(parts) != 2 or not parts[1].startswith('(') or not parts[1].endswith(')'):
            raise ValueError(f'Invalid logical rule: {rule}')
        children = split_top(parts[1][1:-1])
        if not children or (kind == 'NOT' and len(children) != 1):
            raise ValueError(f'Invalid logical operands: {rule}')
        for child in children:
            if not child.startswith('(') or not child.endswith(')'):
                raise ValueError(f'Invalid logical operand: {child}')
            validate_rule(child[1:-1])
        return
    if kind not in SIMPLE or len(parts) not in (2, 3) or not parts[1]:
        raise ValueError(f'Unsupported or malformed source rule: {rule}')
    if len(parts) == 3 and (parts[2] != 'no-resolve' or kind not in {'IP-CIDR','IP-CIDR6','IP-ASN'}):
        raise ValueError(f'Unexpected policy/option in source: {rule}')
    if kind in {'IP-CIDR', 'IP-CIDR6'}:
        net = ipaddress.ip_network(parts[1], strict=True)
        if net.version != (6 if kind == 'IP-CIDR6' else 4):
            raise ValueError(f'Wrong address family: {rule}')
    if kind == 'IP-ASN' and not parts[1].isdigit():
        raise ValueError(f'Invalid ASN: {rule}')


def source_rules(path):
    text = path.read_text()
    comments = [line for line in text.splitlines() if line.startswith('#')]
    if re.search(r'^payload:', text, re.M):
        data = yaml.safe_load(text)
        if set(data) != {'payload'} or not isinstance(data['payload'], list):
            raise ValueError(f'Invalid payload: {path}')
        rules = data['payload']
    else:
        rules = [line.strip() for line in text.splitlines() if line.strip() and not line.startswith('#')]
    if len(rules) != len(set(rules)):
        raise ValueError(f'Duplicate source rules: {path}')
    for rule in rules:
        validate_rule(rule)
    return comments, rules


def domain_rule(domain):
    if not domain or any(c.isspace() for c in domain) or ',' in domain or '*' in domain:
        raise ValueError(f'Invalid domain-set entry: {domain}')
    return ('DOMAIN-SUFFIX,' + domain[1:]) if domain.startswith('.') else ('DOMAIN,' + domain)


def excluded(rule, target):
    if target == 'mihomo' and re.search(r'(?:^|\()(?:USER-AGENT|URL-REGEX),', rule):
        return 'HTTP matching is unavailable in Mihomo routing; retained in Surge'
    if target == 'surge-ios' and re.search(r'(?:^|\()PROCESS-NAME,', rule):
        return 'Process matching is unavailable on Surge iOS; retained on Mac/Mihomo'
    return None


def render():
    outputs, manifest, catalog = {}, {}, {}
    sources = sorted(p for p in (ROOT/'rules').glob('*/*') if p.is_file() and p.parent.name != 'generated')
    for path in sources:
        rel = path.relative_to(ROOT).as_posix()
        key = path.relative_to(ROOT/'rules').with_suffix('').as_posix()
        if key == 'ad/ad':
            comments = [s for s in path.read_text().splitlines() if s.startswith('#')]
            domains = [s for s in path.read_text().splitlines() if s and not s.startswith('#')]
            rules = [domain_rule(s) for s in domains]
        else:
            comments, rules = source_rules(path)
        catalog[key] = rules
        for target in ('mihomo', 'surge', 'surge-ios'):
            omitted = [{'rule': r, 'reason': excluded(r,target)} for r in rules if excluded(r,target)]
            kept = [r for r in rules if not excluded(r,target)]
            out = f'rules/generated/{target}/{key}.list'
            # Surge can use the original large DOMAIN-SET without duplicating it.
            if key == 'ad/ad' and target != 'mihomo':
                out = rel
            else:
                header = ['# Generated by scripts/build_rules.py; edit '+rel, '# Target: '+target]
                outputs[out] = '\n'.join(header + comments + kept) + '\n'
            manifest[f'{target}/{key}'] = {'source':rel, 'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                'output':out, 'count':len(kept), 'excluded':omitted,
                'format':'domain-set' if key=='ad/ad' and target!='mihomo' else 'classical-text'}
    outputs['rules/generated/manifest.json'] = json.dumps(manifest,ensure_ascii=False,indent=2)+'\n'
    for target,filename in [('surge','surge/template.conf'),('surge-ios','surge/template-ios.conf')]:
        lines=['# Generated by scripts/build_rules.py; add private nodes before use.',
               '[General]','loglevel = notify','','[Proxy Group]']
        lines += [g+' = select, REJECT' for g in GROUPS]
        lines += ['','[Rule]']
        for key, group in ROUTES:
            entry=manifest[target+'/'+key]
            kind='DOMAIN-SET' if entry['format']=='domain-set' else 'RULE-SET'
            lines.append(f"{kind},{REMOTE}{entry['output']},{group}")
        outputs[filename]='\n'.join(lines+['FINAL,MATCH'])+'\n'
    active_outputs, active_config, details = render_active(ROOT, REMOTE, outputs)
    outputs.update(active_outputs)
    # Subscription conversion: preserve the exact active rules in the base profile.
    # Converter-specific group selectors live here; the base contains no private nodes.
    old=(ROOT/'clash/remote/clash.ini').read_text()
    tail=old[old.index('exclude_remarks='):]
    tail=tail.replace('enable_rule_generator=false','enable_rule_generator=true').replace('overwrite_original_rules=true','overwrite_original_rules=false')
    lines=['# Generated from the active Surge fragment; rules/providers are inherited from the base.', '[custom]',
           'custom_proxy_group=US`select`(US|美国)`',
           'custom_proxy_group=SOCIAL`select`[]US',
           'custom_proxy_group=AI`select`[]US',
           'custom_proxy_group=NOTION`select`[]US',
           'custom_proxy_group=PROXY`select`(HK|US|香港|美国)`[]DIRECT`',
           'custom_proxy_group=NETFLIX`select`(香港|台湾|美国|英国|新加坡)`',
           'custom_proxy_group=PLAYSTATION`select`(HK|US|香港|美国)`[]DIRECT`']
    outputs['clash/remote/clash.ini']='\n'.join(lines)+'\n\n'+tail
    # Keep deployment DNS/TUN configuration separate from generated routing.
    base_source=ROOT/'clash/remote/basic-source.yaml'
    base=yaml.safe_load(base_source.read_text())
    base.update({k:active_config[k] for k in ('rule-providers','rules')})
    outputs['clash/remote/basic.yaml']='# Generated by scripts/build_rules.py; edit basic-source.yaml for base settings.\n'+yaml.safe_dump(base,sort_keys=False,allow_unicode=True)
    return outputs,manifest,catalog


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    outputs,manifest,_=render()
    stale=[]
    for name,text in outputs.items():
        path=ROOT/name
        if args.check:
            if not path.exists() or path.read_bytes()!=text.encode(): stale.append(name)
        else:
            path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
    unexpected={p.relative_to(ROOT).as_posix() for p in (ROOT/'rules/generated').rglob('*') if p.is_file()}-outputs.keys()
    if unexpected: stale += sorted(unexpected)
    if stale:
        print('Stale/unexpected generated files: '+', '.join(stale),file=sys.stderr);return 1
    print(f'{len(outputs)} generated files verified' if args.check else f'{len(outputs)} files generated')
    print(f'{sum(len(e["excluded"]) for e in manifest.values())} explicit compatibility exclusions in manifest')
    return 0

if __name__=='__main__':
    sys.exit(main())
