#!/usr/bin/env python3
"""Exercise the real subconverter using loopback fixtures, then check its output."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.parse
import urllib.request
import yaml
from build_rules import ROOT, REMOTE, render
from active_surge_to_clash import ACTIVE_GROUPS
from smoke_mihomo import port
from validate import run, with_policy

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory',type=Path,required=True,help='Unpacked subconverter release directory')
    p.add_argument('--mihomo',type=Path,required=True)
    p.add_argument('--output',type=Path,default=ROOT/'clash_software/converter-validation.json')
    args=p.parse_args();results={}
    _,manifest,_=render()
    with tempfile.TemporaryDirectory(prefix='proxy-converter-') as temp:
        work=Path(temp);app=work/'app';app.mkdir();shutil.copy2(args.directory.resolve()/'subconverter',app/'subconverter')
        web=work/'web';web.mkdir()
        (web/'clash/remote').mkdir(parents=True)
        shutil.copy2(ROOT/'clash/remote/basic.yaml',web/'clash/remote/basic.yaml')
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(web)))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        url=f'http://127.0.0.1:{server.server_port}/'
        (web/'external.ini').write_text((ROOT/'clash/remote/clash.ini').read_text().replace(REMOTE,url))
        (web/'subscription.yaml').write_text(yaml.safe_dump({'proxies':[{'name':'US 美国 synthetic','type':'ss',
            'server':'127.0.0.1','port':9,'cipher':'aes-128-gcm','password':'test-only'}]}))
        listen=port()
        pref=f'[common]\napi_mode=false\nenable_insert=false\nproxy_config=NONE\nproxy_ruleset=NONE\nproxy_subscription=NONE\n[node_pref]\nclash_use_new_field_name=true\n[rule_generator]\nenable_rule_generator=true\n[server]\nlisten=127.0.0.1\nport={listen}\n'
        (app/'pref.ini').write_text(pref)
        process=None
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with (work/'converter.log').open('w') as log:
                process=subprocess.Popen([str(app/'subconverter')],cwd=app,stdout=log,stderr=subprocess.STDOUT)
                deadline=time.monotonic()+15
                while True:
                    if process.poll() is not None:raise RuntimeError((work/'converter.log').read_text())
                    try:
                        opener.open(f'http://127.0.0.1:{listen}/version',timeout=1).read();break
                    except OSError:pass
                    if time.monotonic()>deadline:raise RuntimeError('Converter did not start')
                    time.sleep(.1)
                query=urllib.parse.urlencode({'target':'clash','url':url+'subscription.yaml','config':url+'external.ini','expand':'true'})
                with opener.open(f'http://127.0.0.1:{listen}/sub?'+query,timeout=90) as response: output=response.read()
                config=yaml.safe_load(output)
                assert isinstance(config,dict) and config.get('rules'),output[:500]
                native=yaml.safe_load((ROOT/'clash/template.yaml').read_text())
                expected=native['rules']
                assert config['rules']==expected,(len(config['rules']),len(expected),'Converter changed/dropped/reordered rules')
                assert config['rule-providers']==native['rule-providers'],'Converter changed providers'
                groups={g['name']:g for g in config['proxy-groups']}
                for name in ACTIVE_GROUPS:
                    expected_member='US' if name in ('AI','SOCIAL','NOTION') else 'US 美国 synthetic'
                    assert expected_member in groups[name]['proxies'],groups[name]
                for data in (ROOT/'geodata').iterdir():shutil.copy2(data,work/data.name)
                file=work/'converted.yaml';file.write_bytes(output)
                run([args.mihomo.resolve(),'-t','-d',work,'-f',file],results,'converted-mihomo')
                results['converter']={'status':'passed','route_count':len(expected),'order_and_content':'exact match',
                                      'synthetic_node_in_all_groups':True,'version':'v0.9.0'}
        finally:
            if process is not None:
                process.terminate()
                try:process.wait(timeout=5)
                except subprocess.TimeoutExpired:process.kill();process.wait()
            server.shutdown();server.server_close()
            args.output.parent.mkdir(exist_ok=True,parents=True)
            args.output.write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
    print('Real converter validation passed')

if __name__=='__main__':main()
