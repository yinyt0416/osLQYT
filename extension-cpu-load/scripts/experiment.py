"""Run independent paired measurements and preserve raw evidence."""
import csv
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import statistics
import subprocess
import threading
import time
from types import SimpleNamespace
import rq3_worker as worker

OUT = Path('/evidence')
ROOT = '/workdir/cpu-load-study'
CPUS = sorted(os.sched_getaffinity(0))
phase = 'idle'
original_execute = worker.execute

def execute(cmd, cwd, logfile, env=None, cap=300):
    env = (env or os.environ).copy()
    env['CPU_SEARCH_START'] = str(time.monotonic())
    return original_execute(cmd, cwd, logfile, env, cap)
worker.execute = execute

def save(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True))

def progress(message):
    line = datetime.datetime.utcnow().isoformat()+'Z '+message
    print(line, flush=True)
    with (OUT/'progress.log').open('a') as output:
        output.write(line+'\n')

def cpu_counters():
    selected = set('cpu'+str(n) for n in CPUS)
    rows = {}
    for line in Path('/proc/stat').read_text().splitlines():
        parts = line.split()
        if parts and parts[0] in selected:
            values = [int(x) for x in parts[1:9]]
            rows[parts[0]] = (sum(values), values[3]+values[4])
    return rows

def monitor(stop, destination):
    before = cpu_counters()
    with destination.open('w', newline='') as output:
        writer = csv.writer(output)
        writer.writerow(['utc','monotonic','phase','cpu','busy_percent'])
        while not stop.wait(1):
            after = cpu_counters()
            now = time.monotonic()
            for cpu in sorted(after):
                total = after[cpu][0]-before[cpu][0]
                idle = after[cpu][1]-before[cpu][1]
                writer.writerow([datetime.datetime.utcnow().isoformat()+'Z',now,phase,cpu,
                                 100.0*(total-idle)/total if total else 0])
            output.flush()
            before = after

def arguments(repeat, tool):
    return SimpleNamespace(backend='period', root=ROOT, run_id='cpu-load-study',
        subject='CS_reorder_4', tool=tool, repeat=repeat, budget=10000,
        wall_timeout=300, target_timeout=5, native_batch=20)

SUBJECT = next(s for s in worker.SUBJECTS if s[0]=='CS_reorder_4')

def condition(stage, round_id, load, order):
    global phase
    folder = OUT/stage/('round_%02d_load%d'%(round_id,load))
    if (folder/'pair.json').exists():
        progress('RESUME existing '+str(folder))
        return json.loads((folder/'pair.json').read_text())
    if folder.exists():
        folder.rename(str(folder)+'_incomplete_'+str(int(time.time())))
    folder.mkdir(parents=True, exist_ok=False)
    owned = []
    stop = threading.Event()
    thread = threading.Thread(target=monitor, args=(stop, folder/'cpu_samples.csv'))
    repeat = (1000 if stage=='pilot' else 0)+round_id*10+load
    while (Path(ROOT)/'runs'/'CS_reorder_4'/'Period'/str(repeat)).exists() or (Path(ROOT)/'runs'/'CS_reorder_4'/'native'/str(repeat)).exists():
        repeat += 10000
    phase = 'warmup'
    results = {}
    progress('START %s round=%d load=%d order=%s'%(stage,round_id,load,','.join(order)))
    try:
        for _ in range(load):
            owned.append(subprocess.Popen(['yes'],stdout=subprocess.DEVNULL))
        thread.start()
        time.sleep(10)
        save(folder/'condition.json',dict(stage=stage,round=round_id,load=load,cpus=CPUS,
             worker_pids=[p.pid for p in owned],order=order,repeat=repeat,
             workers_alive=all(p.poll() is None for p in owned)))
        for tool in order:
            phase = tool
            results[tool] = worker.run(arguments(repeat, tool), SUBJECT)
            save(folder/(tool+'_result.json'),results[tool])
    finally:
        phase = 'cleanup'
        stop.set()
        if thread.is_alive(): thread.join(3)
        for process in owned:
            if process.poll() is None: process.terminate()
        for process in owned: process.wait()
        for tool in order:
            source = Path(ROOT)/'runs'/'CS_reorder_4'/tool/str(repeat)
            if source.exists(): shutil.copytree(str(source),str(folder/tool))
        save(folder/'cleanup.json',dict(background_returncodes=[p.returncode for p in owned]))
    events = [json.loads(line) for line in (folder/'Period'/'executions.jsonl').read_text().splitlines()]
    unique = {}
    for event in events:
        if event['schedule']>0 and event['schedule'] not in unique:
            unique[event['schedule']] = event
    valid = [e for e in unique.values() if e['completed'] and not e['tool_error']]
    bugs = [e for e in valid if e['program_error']]
    first = min(bugs,key=lambda e:e['finished_monotonic']) if bugs else None
    text = (folder/'Period'/'search.log').read_text(errors='replace')
    clean = re.sub(r'\x1b\[[0-9;]*m','',text)
    assertion_ids = [int(x) for x in re.findall(r'Errors/\d+_(\d+)_assertion',clean)]
    native = results['native']
    timed = statistics.mean([e['seconds'] for e in valid]) if valid else None
    with (folder/'cpu_samples.csv').open() as source:
        samples=list(csv.DictReader(source))
    def busy(which):
        values=[float(s['busy_percent']) for s in samples if s['phase']==which]
        return statistics.mean(values) if values else None
    row=dict(stage=stage,round=round_id,load=load,
        native_s=native['mean_execution_s'],period_s=timed,
        slowdown=timed/native['mean_execution_s'] if timed else None,
        first_bug_schedule=first['schedule'] if first else None,
        first_bug_s=first['finished_monotonic']-first['search_started_monotonic'] if first else None,
        assertion_alignment=bool(first and assertion_ids and first['schedule']==assertion_ids[0]),
        schedules=len(unique),search_status=results['Period']['status'],
        search_wall_s=results['Period']['search_wall_s'],
        target_timeouts=results['Period']['target_timeouts'],
        tool_errors=results['Period']['tool_error_executions'],
        cpu_warmup=busy('warmup'),cpu_native=busy('native'),cpu_period=busy('Period'),
        native_status=native['status'],native_calls=native['completed_executions'])
    save(folder/'pair.json',row)
    progress('RESULT '+json.dumps(row,sort_keys=True))
    return row

def main():
    if len(CPUS)!=4: raise RuntimeError('Expected exactly four allowed CPUs, got '+str(CPUS))
    progress('PREPARE CPUs='+str(CPUS))
    worker.copied_runner(arguments(0,'Period'))
    if (OUT/'prepare.json').exists():
        prepared=json.loads((OUT/'prepare.json').read_text())
    else:
        prepared=worker.prepare(arguments(0,'Period'),SUBJECT)
        save(OUT/'prepare.json',prepared)
    if prepared['status']!='READY': raise RuntimeError(str(prepared))
    subject=Path(ROOT)/'subjects'/'CS_reorder_4'
    if not (OUT/'prepared_subject').exists():
        shutil.copytree(str(subject),str(OUT/'prepared_subject'))
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in subject.iterdir() if p.is_file()}
    save(OUT/'binary_hashes.json',hashes)
    pilots=[condition('pilot',1,0,['native','Period']),condition('pilot',1,4,['native','Period'])]
    for row in pilots:
        if row['search_status']!='OK' or not row['assertion_alignment'] or row['tool_errors']:
            raise RuntimeError('Pilot gate failed: '+str(row))
    if pilots[1]['cpu_warmup']-pilots[0]['cpu_warmup'] < 20:
        raise RuntimeError('Background CPU load did not increase by 20 percentage points')
    progress('PILOTS PASSED')
    for round_id,loads in enumerate([(0,2,4),(2,4,0),(4,0,2),(4,2,0),(2,0,4),(0,4,2)],1):
        order=['native','Period'] if round_id%2 else ['Period','native']
        for load in loads: condition('formal',round_id,load,order)
    progress('COMPLETE 18 formal pairs and 2 pilot pairs')

if __name__=='__main__':
    try: main()
    except Exception as error:
        progress('FAILED '+repr(error))
        raise
