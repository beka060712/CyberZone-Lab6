"""Run the four required scenarios and record server CPU/RAM beside Locust CSVs."""
import csv
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime,timezone
from pathlib import Path
import psutil
import requests

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'docs/lab8/load'
OUT.mkdir(parents=True,exist_ok=True)
flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
log = (OUT/'server.log').open('w',encoding='utf-8')
server = subprocess.Popen([sys.executable,str(ROOT/'tools/lab8/server.py'),
                           '--database',str(ROOT/'instance/lab8-load.sqlite3')],
                          cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,creationflags=flags)
summary = []
try:
    for attempt in range(60):
        try:
            if requests.get('http://127.0.0.1:5088/api/v1/health',timeout=1).status_code == 200:
                break
        except requests.RequestException:
            pass
        if server.poll() is not None:
            raise RuntimeError('Lab server exited; inspect server.log')
        time.sleep(.5)
    else:
        raise RuntimeError('Lab server did not start')
    process = psutil.Process(server.pid)
    # Windows venv python.exe can be a small launcher with the server in a child.
    # Measure the whole owned server tree; the Locust runner is a separate sibling.
    server_processes = [process] + process.children(recursive=True)
    for users,seconds in [(5,60),(20,120),(50,180),(100,180)]:
        prefix = OUT/f'users-{users}'
        print(f'START users={users} duration={seconds}s',flush=True)
        start = time.monotonic()
        with (OUT/f'users-{users}.log').open('w',encoding='utf-8') as output:
            command = [sys.executable,'-m','locust','-f',str(ROOT/'tools/lab8/locustfile.py'),
                       '--host','http://127.0.0.1:5088','--headless','--users',str(users),
                       '--spawn-rate',str(users),'--run-time',f'{seconds}s','--stop-timeout','10',
                       '--csv',str(prefix),'--csv-full-history','--html',str(prefix)+'.html','--only-summary']
            runner = subprocess.Popen(command,cwd=ROOT,stdout=output,stderr=subprocess.STDOUT,creationflags=flags)
            samples = []
            for item in server_processes:
                item.cpu_percent()
            while runner.poll() is None:
                time.sleep(1)
                samples.append({'elapsed_s':round(time.monotonic()-start,2),
                                'cpu_percent':round(sum(p.cpu_percent() for p in server_processes),2),
                                'rss_mib':round(sum(p.memory_info().rss for p in server_processes)/1024**2,2)})
        with (OUT/f'users-{users}-resources.csv').open('w',newline='',encoding='utf-8') as f:
            writer=csv.DictWriter(f,fieldnames=['elapsed_s','cpu_percent','rss_mib'])
            writer.writeheader();writer.writerows(samples)
        with Path(str(prefix)+'_stats.csv').open(encoding='utf-8') as f:
            rows=list(csv.DictReader(f))
        total=next(row for row in rows if row['Name']=='Aggregated')
        entry={'users':users,'duration_s':seconds,'exit_code':runner.returncode,
               'requests':int(total['Request Count']),'failures':int(total['Failure Count']),
               'avg_ms':float(total['Average Response Time']),'p95_ms':float(total['95%']),
               'rps':float(total['Requests/s']),
               'cpu_mean_percent':sum(s['cpu_percent'] for s in samples)/len(samples),
               'cpu_max_percent':max(s['cpu_percent'] for s in samples),
               'ram_peak_mib':max(s['rss_mib'] for s in samples)}
        summary.append(entry)
        (OUT/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
        print('DONE '+json.dumps(entry),flush=True)
    (OUT/'environment.json').write_text(json.dumps({
        'platform':platform.platform(),'python':platform.python_version(),
        'logical_cpus':psutil.cpu_count(),'total_ram_gib':round(psutil.virtual_memory().total/1024**3,2),
        'server':'Waitress 3.0.2, 32 threads, single process, SQLite WAL',
        'measurement':'Server process tree CPU (100% = one logical core), summed RSS MiB; excludes Locust',
        'server_pids':[p.pid for p in server_processes],
        'workload':'Local read-only HTTP workload, 3:2:1 API/home/detail, wait 0.1-0.4 s',
        'completed_utc':datetime.now(timezone.utc).isoformat()
    },indent=2),encoding='utf-8')
finally:
    if server.poll() is None:
        for child in psutil.Process(server.pid).children(recursive=True):
            child.terminate()
    server.terminate()
    try:
        server.wait(timeout=10)
    except subprocess.TimeoutExpired:
        server.kill();server.wait()
    log.close()
