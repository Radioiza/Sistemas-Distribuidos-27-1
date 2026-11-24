"""Repite las pruebas y la medición en una base temporal, sin alterar tus enlaces."""
import argparse
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
import httpx
from medir import measure

p=argparse.ArgumentParser()
p.add_argument('--out',type=Path,default=Path('../evidencias')/('reproduccion_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')))
args=p.parse_args()
output=args.out.resolve();output.mkdir(parents=True,exist_ok=False)
folder=Path(__file__).resolve().parent
subprocess.run([sys.executable,'-m','pytest','-q',str(folder/'test_app.py'),'--junitxml='+str(output/'pruebas.xml')],cwd=folder,check=True)
token=secrets.token_urlsafe(32)
with tempfile.TemporaryDirectory(prefix='enlacecorto-') as tmp:
    env={**os.environ,'ADMIN_TOKEN':token,'DATABASE_URL':'sqlite:///'+str(Path(tmp)/'test.db')}
    env.pop('DEPLOYMENT_ENV',None)
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    base=f'http://127.0.0.1:{port}'
    with (output/'servidor.log').open('w',encoding='utf-8') as log:
        def start():
            process=subprocess.Popen([sys.executable,'-m','uvicorn','app:create_app','--factory','--host','127.0.0.1','--port',str(port)],cwd=folder,env=env,stdout=log,stderr=log)
            for _ in range(100):
                try:
                    if httpx.get(base+'/healthz',timeout=1,trust_env=False).status_code==200:return process
                except httpx.HTTPError:pass
                time.sleep(.1)
            process.terminate();process.wait(timeout=10)
            raise RuntimeError('No inició el servidor; revisa servidor.log')
        process=start()
        try:
            results=measure(base,token,60,20,output/'medicion_local')
            with httpx.Client(base_url=base,headers={'Authorization':'Bearer '+token},trust_env=False,follow_redirects=False) as client:
                r=client.post('/api/links',json={'url':'https://example.org'});r.raise_for_status();code=r.json()['code']
                assert client.get('/r/'+code).status_code==302
            process.terminate();process.wait(timeout=10)
            failures=0
            for _ in range(5):
                try:httpx.get(base+'/r/'+code,timeout=1,trust_env=False)
                except httpx.HTTPError:failures+=1
            process=start()
            r=httpx.get(base+f'/api/links/{code}/stats',headers={'Authorization':'Bearer '+token},trust_env=False)
            r.raise_for_status()
            recovery={'outage_probes':5,'connection_errors_detected':failures,'persistent_visit_after_restart':r.json()['total']==1,'note':'Reinicio del mismo proceso. No es failover.'}
            (output/'recuperacion.json').write_text(json.dumps(recovery,indent=2),encoding='utf-8')
        finally:
            if process.poll() is None:
                process.terminate();process.wait(timeout=10)
print(json.dumps(results,indent=2,ensure_ascii=False))
print('Evidencias guardadas en',output)
raise SystemExit(0 if all(results[k] for k in ['pass_availability','pass_latency','pass_count','pass_freshness']) and failures==5 and recovery['persistent_visit_after_restart'] else 1)
