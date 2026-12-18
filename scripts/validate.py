#!/usr/bin/env python3
"""Validate generated files, references and native parsers without changing system routing."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import yaml
from build_rules import ROOT, REMOTE, GROUPS, ROUTES, render, split_top
from active_surge_to_clash import ACTIVE_MANIFEST


def with_policy(rule, policy):
    parts=split_top(rule)
    return ','.join(parts[:2]+[policy]+parts[2:])


def run(argv, results, label):
    proc=subprocess.run([str(a) for a in argv],capture_output=True,text=True,timeout=180)
    results[label]={'exit_code':proc.returncode,'output':proc.stdout+proc.stderr}
    print(f'{label}: exit {proc.returncode}')
    if proc.returncode or 'error' in (proc.stdout+proc.stderr).lower():
        print(proc.stdout+proc.stderr)
        raise RuntimeError(f'{label} failed')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mihomo',type=Path)
    parser.add_argument('--surge-cli',type=Path)
    parser.add_argument('--output',type=Path,default=ROOT/'clash_software/validation.json')
    args=parser.parse_args()
    results={}
    outputs,manifest,catalog=render()
    for name,text in outputs.items():
        assert (ROOT/name).read_bytes()==text.encode(),f'Stale: {name}'
    config=yaml.safe_load((ROOT/'clash/template.yaml').read_text())
    base=yaml.safe_load((ROOT/'clash/remote/basic.yaml').read_text())
    assert 'fake-ip-filter' in base['dns'] and 'fake-ip-filter' not in base['tun']
    assert 'proxy-server-nameserver' in base['dns'] and 'proxy-nameserver' not in base['dns']
    assert 'cache' not in base['dns']
    assert base['external-controller'].startswith('127.0.0.1:') and not base.get('secret')
    routes=json.loads((ROOT/ACTIVE_MANIFEST).read_text())['routes']
    active_entries=[e for e in routes if 'provider' in e]
    names={g['name'] for g in config['proxy-groups']}|{'REJECT','DIRECT'}
    assert config['rules']==[e['route'] for e in routes if 'route' in e]
    assert config['rules'][-1]=='MATCH,PROXY'
    assert set(config['rule-providers'])=={e['provider'] for e in active_entries}
    for e in routes:
        if 'source_count' in e:
            assert e['count']+len(e['excluded'])==e['source_count']
        if 'route' in e:
            if 'provider' in e: assert e['policy'] in names
    for provider in config['rule-providers'].values():
        assert provider['format']=='text' and provider['behavior']=='classical'
        assert provider['url'].startswith(REMOTE)
        assert (ROOT/provider['url'][len(REMOTE):]).is_file()
    assert config['rules']==base['rules'] and config['rule-providers']==base['rule-providers']
    ini=(ROOT/'clash/remote/clash.ini').read_text()
    assert 'enable_rule_generator=true' in ini and 'overwrite_original_rules=false' in ini
    names=set(GROUPS)|{'DIRECT','REJECT'}
    for filename in ('surge/template.conf','surge/template-ios.conf'):
        lines=(ROOT/filename).read_text().splitlines()
        assert lines[-1]=='FINAL,MATCH'
        for line in lines:
            if line.startswith(('RULE-SET,','DOMAIN-SET,')):
                kind,url,target=line.split(',');assert target in names
                assert url.startswith(REMOTE) and (ROOT/url[len(REMOTE):]).is_file()
    results['static']={'status':'passed','generated_files':len(outputs),'source_sets':len(catalog),
                       'explicit_exclusions':sum(len(e['excluded']) for e in manifest.values())}
    print('Static validation passed')
    try:
        with tempfile.TemporaryDirectory(prefix='proxy-validation-') as temp:
            work=Path(temp)
            for p in (ROOT/'geodata').iterdir():shutil.copy2(p,work/p.name)
            if args.mihomo:
                binary=args.mihomo.resolve()
                run([binary,'-v'],results,'mihomo-version')
                local=yaml.safe_load((ROOT/'clash/template.yaml').read_text())
                for provider in local['rule-providers'].values():
                    src=ROOT/provider.pop('url')[len(REMOTE):]
                    dst=work/provider['path'];dst.parent.mkdir(exist_ok=True);shutil.copy2(src,dst)
                    provider['type']='file'
                # All providers, including opt-in services, must be parsed at runtime.
                for key,entry in manifest.items():
                    if not key.startswith('mihomo/'):continue
                    name=key[len('mihomo/'):].replace('/','_')
                    dst=work/'providers'/f'{name}.list';shutil.copy2(ROOT/entry['output'],dst)
                    local['rule-providers'][name]={'type':'file','behavior':'classical','format':'text','path':str(dst)}
                file=work/'config.yaml';file.write_text(yaml.safe_dump(local,sort_keys=False))
                run([binary,'-t','-d',work,'-f',file],results,'mihomo-native-profile')
                # Flatten every supported rule into main rules as well: this parser fails
                # on invalid rules instead of potentially skipping provider entries.
                flat=dict(local);flat.pop('rule-providers');flat['rules']=[]
                for entry in manifest.values():
                    if not entry['output'].startswith('rules/generated/mihomo/'):continue
                    rules=[s for s in (ROOT/entry['output']).read_text().splitlines() if s and not s.startswith('#')]
                    flat['rules'] += [with_policy(r,'REJECT') for r in rules]
                for entry in active_entries:
                    rules=[s for s in (ROOT/entry['output']).read_text().splitlines() if s and not s.startswith('#')]
                    flat['rules'] += [with_policy(r,'REJECT') for r in rules]
                flat['rules'].append('MATCH,REJECT')
                file=work/'all-rules.yaml';file.write_text(yaml.safe_dump(flat,sort_keys=False))
                run([binary,'-t','-d',work,'-f',file],results,'mihomo-all-rules')
                merged=dict(base);merged['proxy-groups']=local['proxy-groups'];merged['rule-providers']=local['rule-providers'];merged['rules']=local['rules']
                file=work/'base.yaml';file.write_text(yaml.safe_dump(merged,sort_keys=False))
                run([binary,'-t','-d',work,'-f',file],results,'mihomo-conversion-base')
                from smoke_mihomo import smoke
                results['mihomo-runtime']=smoke(binary,work,local,manifest,active_entries)
            else:results['mihomo']={'status':'not_run','reason':'No --mihomo provided'}
            if args.surge_cli:
                for target,filename in [('surge','surge/template.conf'),('surge-ios','surge/template-ios.conf')]:
                    text=(ROOT/filename).read_text()
                    # Localize URLs to test unpublished working-tree files.
                    for entry in manifest.values():
                        text=text.replace(REMOTE+entry['output'],str(ROOT/entry['output']))
                    file=work/(target+'.conf');file.write_text(text)
                    run([args.surge_cli.resolve(),'--check',file],results,target+'-profile')
                    flat=['[General]','loglevel = notify','[Rule]']
                    for key,rules in catalog.items():
                        entry=manifest[target+'/'+key]
                        omitted={r['rule'] for r in entry['excluded']}
                        flat += [with_policy(r,'REJECT') for r in rules if r not in omitted]
                    flat.append('FINAL,REJECT')
                    file=work/(target+'-all.conf');file.write_text('\n'.join(flat)+'\n')
                    run([args.surge_cli.resolve(),'--check',file],results,target+'-all-rules')
            else:results['surge']={'status':'not_run','reason':'No --surge-cli provided'}
    finally:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
    print('Validation completed; report: '+str(args.output))

if __name__=='__main__':main()
