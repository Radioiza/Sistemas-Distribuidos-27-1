"""Carga a tasa fija y frescura. No sigue el destino externo del enlace."""
import argparse
import concurrent.futures
import csv
import json
import math
import os
import platform
import time
from datetime import datetime, timezone
from pathlib import Path
import httpx


def measure(base, token, duration, rps, output):
    output.mkdir(parents=True, exist_ok=True)
    headers={'Authorization':'Bearer '+token}
    destination='https://www.ipn.mx/'
    with httpx.Client(base_url=base,headers=headers,timeout=5,follow_redirects=False,trust_env=False) as c:
        made=c.post('/api/links',json={'url':destination}); made.raise_for_status()
        code=made.json()['code']
        start_utc=datetime.now(timezone.utc).isoformat()
        start=time.perf_counter()
        def request(i):
            scheduled=start+i/rps
            began=time.perf_counter()
            try:
                r=c.get('/r/'+code)
                status=r.status_code
                correct=status==302 and r.headers.get('location')==destination
            except httpx.HTTPError:
                status=0;correct=False
            finished=time.perf_counter()
            return {'sample':i+1,'status':status,'correct':correct,
                    'latency_ms':round((finished-began)*1000,3),
                    'schedule_lag_ms':round(max(0,began-scheduled)*1000,3),
                    'scheduled_latency_ms':round((finished-scheduled)*1000,3)}
        with concurrent.futures.ThreadPoolExecutor(max_workers=40) as executor:
            pending=[]
            for i in range(duration*rps):
                time.sleep(max(0,start+i/rps-time.perf_counter()))
                pending.append(executor.submit(request,i))
            rows=[f.result() for f in pending]
        elapsed=time.perf_counter()-start
        counts=c.get(f'/api/links/{code}/stats');counts.raise_for_status()
        total=counts.json()['total']
        # Sondeo separado: confirma visibilidad de cada incremento, sin concurrencia.
        fresh=[]
        for i in range(30):
            before=c.get(f'/api/links/{code}/stats').json()['total']
            t=time.perf_counter(); redirect=c.get('/r/'+code)
            visible=False
            if redirect.status_code==302:
                while time.perf_counter()-t<60:
                    if c.get(f'/api/links/{code}/stats').json()['total']>=before+1:
                        visible=True;break
                    time.sleep(.1)
            fresh.append({'sample':i+1,'visible':visible,'delay_ms':round((time.perf_counter()-t)*1000,3)})
        c.get('/openapi.json').raise_for_status()
        (output/'openapi.json').write_text(json.dumps(c.get('/openapi.json').json(),ensure_ascii=False,indent=2),encoding='utf-8')
    good=sum(r['correct'] for r in rows)
    fast=sum(r['correct'] and r['scheduled_latency_ms']<500 for r in rows)
    p95=sorted(r['scheduled_latency_ms'] for r in rows)[math.ceil(.95*len(rows))-1]
    report={'started_utc':start_utc,'finished_utc':datetime.now(timezone.utc).isoformat(),
            'environment':'Destino medido: '+base+'; motor y configuración deben documentarse por separado',
            'python':platform.python_version(),'platform':platform.platform(),
            'base_url':base,'duration_configured_seconds':duration,'elapsed_seconds':round(elapsed,3),
            'rps_target':rps,'requests':len(rows),'successful_redirects':good,'errors':len(rows)-good,
            'availability_percent':round(100*good/len(rows),4),
            'p95_scheduled_ms':p95,'fast_correct_percent':round(100*fast/len(rows),4),
            'max_schedule_lag_ms':max(r['schedule_lag_ms'] for r in rows),
            'visits_recorded_after_load':total,'freshness_samples':len(fresh),
            'freshness_good':sum(r['visible'] and r['delay_ms']<60000 for r in fresh),
            'freshness_max_ms':max(r['delay_ms'] for r in fresh),
            'pass_availability':good/len(rows)>=.99,'pass_latency':fast/len(rows)>=.95,
            'pass_count':total==good,'pass_freshness':all(r['visible'] and r['delay_ms']<60000 for r in fresh),
            'scope':'Ventana breve y caché caliente tras preparación. La ubicación de cliente y servidor debe documentarse. No acredita SLO mensual.'}
    for name,data in [('solicitudes.csv',rows),('frescura.csv',fresh)]:
        with (output/name).open('w',newline='',encoding='utf-8') as f:
            writer=csv.DictWriter(f,fieldnames=data[0].keys());writer.writeheader();writer.writerows(data)
    (output/'resultado.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',default='http://127.0.0.1:8000');p.add_argument('--seconds',type=int,default=60);p.add_argument('--rps',type=int,default=20);p.add_argument('--out',type=Path,default=Path('../evidencias/medicion_nueva'));args=p.parse_args()
    if args.seconds<1 or not 1<=args.rps<=100: p.error('seconds > 0 y rps entre 1 y 100')
    result=measure(args.base,os.environ['ADMIN_TOKEN'],args.seconds,args.rps,args.out)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    raise SystemExit(0 if all(result[k] for k in ['pass_availability','pass_latency','pass_count','pass_freshness']) else 1)
