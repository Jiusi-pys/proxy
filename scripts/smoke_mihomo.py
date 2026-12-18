"""Run an isolated local proxy and inspect provider loading plus routing logs."""
import json
from pathlib import Path
import socket
import subprocess
import threading
import time
import urllib.request
import yaml
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

class Proxy(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200);self.send_header('Content-Length','2');self.end_headers();self.wfile.write(b'OK')
    def do_CONNECT(self):
        self.send_response(200);self.end_headers()
        self.connection.settimeout(5)
        # Terminate the tunnel locally. Never connect to the requested hostname.
        request=self.rfile.readline()
        while request and request not in (b'\r\n',b'\n'):
            request=self.rfile.readline()
        self.connection.sendall(b'HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nOK')
    def log_message(self,*args):pass


def port():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));return s.getsockname()[1]


def smoke(binary,work,config,manifest,active_entries):
    proxy=ThreadingHTTPServer(('127.0.0.1',0),Proxy)
    thread=threading.Thread(target=proxy.serve_forever,daemon=True);thread.start()
    api_port,mixed=port(),port()
    config=dict(config)
    config.update({'mixed-port':mixed,'external-controller':f'127.0.0.1:{api_port}',
        'allow-lan':False,'bind-address':'127.0.0.1','log-level':'debug','find-process-mode':'off',
        'tun':{'enable':False},'dns':{'enable':False},'hosts':{'bilibili.com':'127.0.0.1','not-a-service.invalid':'192.0.2.123'},
        'proxies':[{'name':'local-test','type':'http','server':'127.0.0.1','port':proxy.server_port}]})
    config['proxy-groups']=[{'name':g['name'],'type':'select','proxies':['local-test']} for g in config['proxy-groups']]
    file=work/'runtime.yaml';file.write_text(yaml.safe_dump(config,sort_keys=False))
    log=work/'runtime.log'
    # Disable environment proxy use for control requests.
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    process=None
    try:
        with log.open('w') as output:
            process=subprocess.Popen([str(binary),'-d',str(work),'-f',str(file)],stdout=output,stderr=subprocess.STDOUT)
            endpoint=f'http://127.0.0.1:{api_port}/providers/rules'
            deadline=time.monotonic()+30
            while True:
                if process.poll() is not None:raise RuntimeError(log.read_text())
                try:
                    with opener.open(endpoint,timeout=1) as response: providers=json.load(response)['providers']
                    if len(providers)==len(config['rule-providers']) and all(p['ruleCount']>0 for p in providers.values()):break
                except (OSError,ValueError):pass
                if time.monotonic()>deadline:raise RuntimeError('Providers did not initialize: '+log.read_text())
                time.sleep(.1)
            counts={name:p['ruleCount'] for name,p in providers.items()}
            for key,entry in manifest.items():
                if key.startswith('mihomo/'):
                    name=key[len('mihomo/'):].replace('/','_')
                    assert counts[name]==entry['count'],(name,counts[name],entry['count'])
            for e in active_entries:
                assert counts[e['provider']]==e['count'],(e['provider'],counts[e['provider']],e['count'])
            cases=[('api.openai.com','AI'),('github.com','PROXY'),('netflix.com','NETFLIX'),
                   ('tiktok.com','SOCIAL'),('instagram.com','SOCIAL'),('notion.so','NOTION'),
                   ('not-a-service.invalid','PROXY'),('bilibili.com','DIRECT')]
            observations=[]
            for host,expected in cases:
                target_port=proxy.server_port if expected=='DIRECT' else 80
                with socket.create_connection(('127.0.0.1',mixed),timeout=5) as conn:
                    conn.settimeout(5)
                    conn.sendall(f'GET http://{host}:{target_port}/ HTTP/1.1\r\nHost: {host}:{target_port}\r\nConnection: close\r\n\r\n'.encode())
                    try: reply=conn.recv(4096)
                    except (ConnectionResetError,socket.timeout):reply=b''
                deadline=time.monotonic()+3
                while True:
                    lines=[s for s in log.read_text().splitlines() if host+':'+str(target_port) in s and ('using '+expected in s or 'dial '+expected+' ' in s)]
                    if lines:break
                    if time.monotonic()>deadline:raise AssertionError((host,expected,log.read_text()))
                    time.sleep(.05)
                if expected!='REJECT':assert b'200 OK' in reply,(host,reply)
                observations.append({'host':host,'expected_policy':expected,'log':lines[-1]})
            text=log.read_text()
            assert 'level=error' not in text.lower(),text
            return {'status':'passed','provider_counts':counts,'routing_cases':observations,
                    'isolation':'loopback proxy/API; no TUN, system proxy, external destination or MITM enabled'}
    finally:
        if process is not None:
            process.terminate()
            try:process.wait(timeout=5)
            except subprocess.TimeoutExpired:process.kill();process.wait()
        proxy.shutdown();proxy.server_close()
