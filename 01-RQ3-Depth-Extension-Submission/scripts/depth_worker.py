#!/usr/bin/env python3
"""Isolated PERIOD depth experiment. Does not modify the upstream scheduler."""
import argparse, hashlib, json, os, re, resource, shutil, signal
import statistics, subprocess, tarfile, time
from pathlib import Path

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def stop_tree(pid):
    try: os.kill(pid, signal.SIGSTOP)
    except OSError: pass
    parents = {}
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                s=(p/'stat').read_text(); parents[int(p.name)]=int(s[s.rfind(')')+2:].split()[1])
            except (OSError, ValueError, IndexError): pass
    owned={pid}
    while True:
        more={p for p, parent in parents.items() if parent in owned}
        if more.issubset(owned): break
        owned.update(more)
    for p in owned:
        try: os.kill(p, signal.SIGKILL)
        except OSError: pass

def install_runner(root):
    upstream=Path('/workdir/PERIOD/tool/DBDS')
    folder=root/'runner'; folder.mkdir(parents=True,exist_ok=True)
    # Dependencies remain at their original path; the measurement copy is isolated.
    original=(upstream/'run_PDS.py').read_text(encoding='utf-8')
    needle='def create_DBDS_subprocess(check_STDOUT, check_STDERR):\n'
    assert original.count(needle)==1
    modified='from rq3_depth_timing import wrap_process, record_bug, record_end\n'+original
    modified=modified.replace(needle,needle+'    rq3_started = time.monotonic()\n',1)
    assert modified.count('    return process\n')==1
    modified=modified.replace('    return process\n','    return wrap_process(process, rq3_started, globals().get("rounds", -1))\n',1)
    needle='            total_errors_interleavings[0] = total_errors_interleavings[0] + 1\n'
    assert modified.count(needle)==1
    modified=modified.replace(needle,needle+'            record_bug(rounds, total_errors_interleavings[0])\n',1)
    needle='print("\\033[4;36mEnd Testing!\\n\\033[0m")'
    assert modified.count(needle)==1
    modified=modified.replace(needle,'record_end(rounds, reach_runs_limit, total_errors_interleavings[0])\n'+needle,1)
    (folder/'run_PDS_depth.py').write_text(modified,encoding='utf-8')
    shutil.copy2('/tmp/rq3-depth/rq3_depth_timing.py',str(folder))
    shutil.copy2('/tmp/rq3-depth/rq3_timing.py',str(folder))
    return dict(original_sha256=digest(upstream/'run_PDS.py'),instrumented_sha256=digest(folder/'run_PDS_depth.py'),
                dependency_path=str(upstream),description='Only process timing, bug observation and final budget-state hooks added')

def run(a):
    root=Path(a.root); source=Path(a.prepared)/a.subject
    runpath=root/'runs'/a.subject/('depth_'+str(a.depth))/('run_'+str(a.repeat))
    runpath.mkdir(parents=True,exist_ok=False)
    for name in ['instrumented','mempair.instrumented.npz','native','build_manifest.json']:
        shutil.copy2(str(source/name),str(runpath/name))
    runner=root/'runner/run_PDS_depth.py'
    env=os.environ.copy()
    env.update(ASAN_OPTIONS='abort_on_error=1:detect_leaks=0',LLVM_COMPILER='clang',
               PYTHONPATH=str(root/'runner')+':/workdir/PERIOD/tool/DBDS:'+env.get('PYTHONPATH',''),
               RQ3_TIMING_OUT=str(runpath/'executions.jsonl'),RQ3_BUG_OUT=str(runpath/'bugs.jsonl'),
               RQ3_END_OUT=str(runpath/'end.json'))
    # Native is measured for each subject/depth/repetition, paired with that search.
    native=[]
    for i in range(20):
        started=time.monotonic()
        p=subprocess.Popen(['./native'],cwd=str(runpath),env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,preexec_fn=os.setsid)
        timed=False
        try: data,_=p.communicate(timeout=5); rc=p.returncode
        except subprocess.TimeoutExpired: stop_tree(p.pid); data,_=p.communicate(); rc=124; timed=True
        elapsed=time.monotonic()-started
        (runpath/('native_%02d.log'%i)).write_bytes(data)
        from rq3_timing import classify
        bug,invalid=classify(data,rc)
        native.append(dict(seconds=elapsed,returncode=rc,timeout=timed,program_error=bug,
                           tool_error=invalid or (rc!=0 and not bug and not timed)))
    (runpath/'native.json').write_text(json.dumps(native,indent=2))
    shutil.copy2(str(runpath/'instrumented'),str(runpath/'program'))
    shutil.copy2(str(runpath/'mempair.instrumented.npz'),str(runpath/'mempair.program.npz'))
    cmd=['python3','-u',str(runner),'-y','-z','-d',str(a.depth),'-f',str(a.budget),'-t','5','./program']
    start=time.monotonic(); env['RQ3_SEARCH_STARTED']=str(start)
    with (runpath/'search.log').open('wb') as f:
        p=subprocess.Popen(cmd,cwd=str(runpath),env=env,stdout=f,stderr=subprocess.STDOUT,preexec_fn=os.setsid)
        timed=False
        try: rc=p.wait(timeout=a.cap)
        except subprocess.TimeoutExpired: stop_tree(p.pid); p.wait(); rc=124; timed=True
    wall=time.monotonic()-start
    def rows(name):
        path=runpath/name
        if not path.exists(): return []
        return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    events=rows('executions.jsonl'); bugs=rows('bugs.jsonl')
    end=json.loads((runpath/'end.json').read_text()) if (runpath/'end.json').exists() else {}
    valid=[e for e in events if e['completed'] and not e['tool_error']]
    text=re.sub(r'\x1b\[[0-9;]*m','',(runpath/'search.log').read_text(errors='replace'))
    tested=[int(n) for n in re.findall(r'^test\s+(\d+)(?:\s+for prefix.*)?:',text,re.M)]
    # Upstream prints budget+1 before testing its limit; exclude that unexecuted line.
    tested=[n for n in tested if n<=a.budget]
    invalid=sum(e['tool_error'] for e in events)
    target_timeouts=sum(e['timeout'] for e in events)
    status=('WALL_TIMEOUT' if timed else 'RUNNER_ERROR' if rc else 'TOOL_ERROR' if invalid else
            'TARGET_TIMEOUTS' if target_timeouts else 'INCOMPLETE' if not end else
            'BUDGET_REACHED' if end['budget_reached'] else 'COMPLETE')
    native_valid=all(not n['tool_error'] and not n['timeout'] for n in native)
    ns=statistics.mean(n['seconds'] for n in native) if native_valid else None
    ts=statistics.mean(e['seconds'] for e in valid) if valid else None
    row=dict(subject=a.subject,depth=a.depth,repeat=a.repeat,status=status,search_wall_s=wall,
             schedules_observed=len(set(tested)),completed_target_invocations=len(valid),
             tool_reported_error_interleavings=end.get('errors',len(bugs)),
             first_bug_schedule=bugs[0]['schedule'] if bugs else None,
             first_bug_wall_s=bugs[0]['search_elapsed_s'] if bugs else None,
             native_valid=native_valid,native_s=ns,tool_s=ts,
             slowdown=ts/ns if ts and ns and status=='COMPLETE' else None,
             partial_call_slowdown=ts/ns if ts and ns else None,
             target_timeouts=target_timeouts,tool_errors=invalid,exit_code=rc,
             budget=a.budget,wall_cap_s=a.cap,target_timeout_s=5,command=cmd,
             source_manifest=json.loads((source/'build_manifest.json').read_text()),
             binary_sha256=digest(source/'instrumented'),native_sha256=digest(source/'native'))
    (runpath/'result.json').write_text(json.dumps(row,indent=2))
    with tarfile.open(str(runpath/'artifacts.tar.gz'),'w:gz') as t:
        for path in runpath.iterdir():
            if path.name=='artifacts.tar.gz': continue
            t.add(str(path),arcname=path.name)
    print('RQ3_RESULT='+json.dumps(row),flush=True)

if __name__=='__main__':
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    p=argparse.ArgumentParser(); p.add_argument('--root',required=True)
    p.add_argument('--prepared',default='/workdir/rq3-unified20261120v2/subjects')
    p.add_argument('--install',action='store_true'); p.add_argument('--subject')
    p.add_argument('--depth',type=int,default=1); p.add_argument('--repeat',type=int,default=1)
    p.add_argument('--budget',type=int,default=10000); p.add_argument('--cap',type=int,default=300)
    a=p.parse_args()
    if a.install: print(json.dumps(install_runner(Path(a.root)),indent=2))
    else: run(a)
