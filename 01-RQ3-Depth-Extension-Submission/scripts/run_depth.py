#!/usr/bin/env python3
"""Windows host coordinator; serial runs with durable archives and resume support."""
import argparse, datetime, json, os, subprocess, tarfile
from pathlib import Path

PACKAGE=Path(__file__).resolve().parent.parent
BASE=Path(os.environ.get('RQ3_OUTPUT_DIR',str(PACKAGE)))
DOCKER=os.environ.get('DOCKER_EXE',r'C:\Program Files\Docker\Docker\resources\bin\docker.exe')
CONTAINER=os.environ.get('PERIOD_CONTAINER','period-env')
ROOT=os.environ.get('RQ3_CONTAINER_ROOT','/workdir/rq3-depth-20261129')
SUBJECTS=['CS_account','CS_reorder_4','CS_token_ring']

def command(args,timeout=420):
    p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    if p.returncode: raise RuntimeError(p.stdout.decode('utf-8','replace')+p.stderr.decode('utf-8','replace'))
    return p.stdout.decode('utf-8','replace')

def run(subject,depth,repeat,pilot=False):
    root=ROOT+'-pilot' if pilot else ROOT
    dest=BASE/('pilot' if pilot else 'raw')/subject/('depth_'+str(depth))/('run_'+str(repeat))
    if (dest/'result.json').exists(): return json.loads((dest/'result.json').read_text())
    args=[DOCKER,'exec',CONTAINER,'env','LC_ALL=C.UTF-8','LANG=C.UTF-8','python3',
          '/tmp/rq3-depth/depth_worker.py','--root',root,'--subject',subject,
          '--depth',str(depth),'--repeat',str(repeat),'--cap','60' if pilot else '300',
          '--prepared',os.environ.get('RQ3_PREPARED','/workdir/rq3-unified20261120v2/subjects')]
    print(datetime.datetime.now().isoformat(),subject,depth,repeat,'PILOT' if pilot else 'FORMAL',flush=True)
    output=command(args)
    lines=[x[len('RQ3_RESULT='):] for x in output.splitlines() if x.startswith('RQ3_RESULT=')]
    if len(lines)!=1: raise RuntimeError(output)
    row=json.loads(lines[0]); dest.mkdir(parents=True,exist_ok=True)
    remote=root+'/runs/'+subject+'/depth_'+str(depth)+'/run_'+str(repeat)+'/artifacts.tar.gz'
    command([DOCKER,'cp',CONTAINER+':'+remote,str(dest/'artifacts.tar.gz')])
    with tarfile.open(dest/'artifacts.tar.gz') as t:
        for name in ['result.json','search.log','executions.jsonl','bugs.jsonl','end.json','native.json']:
            try:
                member=t.extractfile(name)
                if member: (dest/name).write_bytes(member.read())
            except KeyError: pass
    if not (dest/'result.json').exists(): raise RuntimeError('Archive missing result.json')
    print('RESULT',row['status'],'wall',round(row['search_wall_s'],3),'schedules',row['schedules_observed'],
          'errors',row['tool_reported_error_interleavings'],flush=True)
    return row

def main():
    BASE.mkdir(parents=True,exist_ok=True)
    p=argparse.ArgumentParser(); p.add_argument('--pilot',action='store_true'); a=p.parse_args()
    if a.pilot:
        # Highest depth checks runtime and measurement hooks before committing to the protocol.
        command([DOCKER,'exec',CONTAINER,'env','LC_ALL=C.UTF-8','python3','/tmp/rq3-depth/depth_worker.py',
                 '--root',ROOT+'-pilot','--install'])
        for s in SUBJECTS: run(s,4,0,True)
        return
    protocol=dict(experiment='RQ3 search-depth sensitivity',author='Yuchen Li (1240016951)',
                  subjects=SUBJECTS,depths=[1,2,3,4],repeats=3,schedule_budget=10000,
                  search_wall_cap_s=300,target_timeout_s=5,native_calls_per_pair=20,full_deep_run=True,
                  order='repeat-major, cyclic depth rotation; subjects cyclically rotated between repeats',
                  seed='not used: systematic scheduler; OS interleavings remain nondeterministic',
                  primary_metrics=['search_wall_s','first_bug_wall_s','schedules_observed','tool_reported_error_interleavings'],
                  secondary_metric='mean completed target invocation latency / paired mean native latency',
                  statuses=['COMPLETE','BUDGET_REACHED','WALL_TIMEOUT','TARGET_TIMEOUTS','TOOL_ERROR','RUNNER_ERROR','INCOMPLETE'],
                  limitations=['Error interleavings are not distinct defects','Initialization/import time included in search and first-bug wall time',
                               'Process invocation counts include initialization and retests; schedule count parsed separately',
                               'Noncomplete slowdown excluded from complete-search summaries; partial values retained separately',
                               'Reuses the instrumented and native binaries from prior RQ3; source and binary hashes retained',
                               'Flag -z is fixed at all depths: default PERIOD skips stage-1 schedules at depth >=4; this is a full-deep-run sensitivity extension'])
    (BASE/'protocol.json').write_text(json.dumps(protocol,indent=2),encoding='utf-8')
    for repeat in range(1,4):
        depths=[1,2,3,4]; offset=repeat-1; depths=depths[offset:]+depths[:offset]
        subjects=SUBJECTS[offset:]+SUBJECTS[:offset]
        for depth in depths:
            for subject in subjects:
                row=run(subject,depth,repeat)
                if row['status'] in ['RUNNER_ERROR','TOOL_ERROR','INCOMPLETE']:
                    raise RuntimeError('Measurement requires inspection: '+json.dumps(row))
                (BASE/'progress.json').write_text(json.dumps(dict(last=row,
                    completed=len(list((BASE/'raw').glob('*/*/*/result.json'))),planned=36),indent=2),encoding='utf-8')
    print('ALL_36_RUNS_FINISHED',flush=True)

if __name__=='__main__': main()
