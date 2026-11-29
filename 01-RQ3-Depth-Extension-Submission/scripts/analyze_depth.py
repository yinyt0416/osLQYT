#!/usr/bin/env python3
"""Independently audit raw evidence, rebuild CSV tables, and plot the experiment."""
import csv, hashlib, json, os, re, statistics, tarfile
from collections import Counter
from pathlib import Path

PACKAGE=Path(__file__).resolve().parent.parent
BASE=Path(os.environ.get('RQ3_OUTPUT_DIR',str(PACKAGE)))
SUBJECTS=['CS_account','CS_reorder_4','CS_token_ring']
METRICS=['search_wall_s','schedules_observed','tool_reported_error_interleavings',
         'first_bug_wall_s','first_bug_schedule','native_s','tool_s','slowdown']

def mean(x): return statistics.mean(x) if x else None
def sd(x): return statistics.stdev(x) if len(x)>1 else None
def check_close(a,b): assert abs(a-b)<max(1e-10,abs(b)*1e-9),(a,b)
def readlines(p): return [json.loads(s) for s in p.read_text().splitlines() if s.strip()] if p.exists() else []
def write_csv(path,rows):
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def audit():
    rows=[]; native_total=0; invocations=0; errors=0
    expected={(s,d,r) for s in SUBJECTS for d in range(1,5) for r in range(1,4)}
    found=set()
    for p in sorted((BASE/'raw').glob('*/*/*/result.json')):
        row=json.loads(p.read_text()); key=(row['subject'],row['depth'],row['repeat'])
        assert key in expected and key not in found,key
        found.add(key)
        text=re.sub(r'\x1b\[[0-9;]*m','',(p.parent/'search.log').read_text(errors='replace'))
        events=readlines(p.parent/'executions.jsonl'); bugs=readlines(p.parent/'bugs.jsonl')
        native=json.loads((p.parent/'native.json').read_text())
        valid=[e for e in events if e['completed'] and not e['tool_error']]
        tested={int(n) for n in re.findall(r'^test\s+(\d+)(?:\s+for prefix.*)?:',text,re.M) if int(n)<=row['budget']}
        assert len(tested)==row['schedules_observed']
        assert len(valid)==row['completed_target_invocations']
        assert len(bugs)==len(re.findall(r'\[Error Found\]:',text))==row['tool_reported_error_interleavings']
        assert len(native)==20
        assert row['native_valid'] and all(not n['timeout'] and not n['tool_error'] for n in native)
        check_close(mean([n['seconds'] for n in native]),row['native_s'])
        check_close(mean([e['seconds'] for e in valid]),row['tool_s'])
        assert all(not e['tool_error'] and not e['timeout'] for e in events)
        if row['status']=='COMPLETE':
            assert 'End Testing!' in text
            end=json.loads((p.parent/'end.json').read_text()); assert not end['budget_reached']
            assert end['rounds']==len(tested)
            assert int(re.findall(r'Total Error Interleavings: (\d+)',text)[-1])==len(bugs)
            check_close(row['tool_s']/row['native_s'],row['slowdown'])
        if bugs:
            assert row['first_bug_schedule']==bugs[0]['schedule']
            check_close(row['first_bug_wall_s'],bugs[0]['search_elapsed_s'])
            assert 0<=row['first_bug_wall_s']<=row['search_wall_s']
        else: assert row['first_bug_schedule'] is None and row['first_bug_wall_s'] is None
        assert int(re.findall(r'bugDepth: (\d+)',text)[-1])==row['depth']
        assert '-z' in row['command']
        source=PACKAGE/'sources/prepared_subjects'/row['subject']
        assert hashlib.sha256((source/'instrumented').read_bytes()).hexdigest()==row['binary_sha256']
        assert hashlib.sha256((source/'native').read_bytes()).hexdigest()==row['native_sha256']
        for name,h in row['source_manifest']['source_hashes'].items():
            assert hashlib.sha256((source/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==h
        with tarfile.open(p.parent/'artifacts.tar.gz') as t:
            assert json.load(t.extractfile('result.json'))==row
            error_files=[m for m in t.getmembers() if '/Errors/' in m.name and m.isfile()]
            assert len(error_files)==len(bugs)
            assert all(b'Assertion' in t.extractfile(m).read() or b'assertion' in t.extractfile(m).read() for m in error_files)
        row['raw_path']=str(p.parent.relative_to(BASE)).replace('\\','/')
        row.pop('command'); row.pop('source_manifest')
        rows.append(row); native_total+=len(native); invocations+=len(valid); errors+=len(bugs)
    assert found==expected,('Missing slots',expected-found)
    summary=[]
    for subject in SUBJECTS:
        for depth in range(1,5):
            selected=[r for r in rows if (r['subject'],r['depth'])==(subject,depth)]
            out=dict(subject=subject,depth=depth,n=len(selected),complete=sum(r['status']=='COMPLETE' for r in selected),
                     budget_reached=sum(r['status']=='BUDGET_REACHED' for r in selected),
                     wall_timeouts=sum(r['status']=='WALL_TIMEOUT' for r in selected),
                     bug_detected_runs=sum(r['first_bug_schedule'] is not None for r in selected))
            for metric in METRICS:
                vals=[r[metric] for r in selected if r[metric] is not None and (metric!='slowdown' or r['status']=='COMPLETE')]
                out[metric+'_n']=len(vals); out[metric+'_mean']=mean(vals); out[metric+'_sd']=sd(vals)
            summary.append(out)
    (BASE/'data').mkdir(exist_ok=True)
    write_csv(BASE/'data/depth_runs.csv',rows); write_csv(BASE/'data/depth_summary.csv',summary)
    result=dict(passed=True,formal_slots=len(rows),native_invocations=native_total,
                completed_controlled_invocations=invocations,retained_error_interleaving_records=errors,
                statuses=dict(Counter(r['status'] for r in rows)),
                checks=['36 unique planned slots','Raw schedule lines and final round counter',
                        'Bug hooks vs runner log vs saved assertion evidence','Native means and latency ratios',
                        'First bug positions and timestamps','Depth flags and fixed -z','Source and binary hashes',
                        'Archive result JSON equals extracted result JSON','Native and controlled tool/timeout diagnostics'])
    (BASE/'data/audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
    return rows,summary

def plots(summary):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
                         'axes.spines.right':False,'pdf.fonttype':42,'svg.fonttype':'none'})
    colors=['#0072B2','#D55E00','#009E73']; markers=['o','s','^']
    def panel(ax,metric,label,log=False):
        for subject,color,marker in zip(SUBJECTS,colors,markers):
            records=[r for r in summary if r['subject']==subject]
            x=[r['depth'] for r in records]; y=[r[metric+'_mean'] for r in records]
            y=[float('nan') if v is None else v for v in y]
            e=[r[metric+'_sd'] or 0 for r in records]
            ax.errorbar(x,y,yerr=e,label=subject.replace('CS_',''),color=color,marker=marker,capsize=3,lw=1.6)
        ax.set(xlabel='Maximum bug depth',ylabel=label,xticks=[1,2,3,4])
        if log: ax.set_yscale('log')
        ax.grid(axis='y',alpha=.22)
    folder=BASE/'figures'; folder.mkdir(exist_ok=True)
    fig,axes=plt.subplots(1,2,figsize=(10.5,3.8),layout='constrained')
    panel(axes[0],'search_wall_s','Search wall time (s)',True)
    panel(axes[1],'tool_reported_error_interleavings','Reported error interleavings')
    axes[0].set_title('(a) Search cost'); axes[1].set_title('(b) Error exposure')
    axes[1].legend(frameon=False)
    for ext in ['png','pdf','svg']: fig.savefig(folder/('depth_cost_and_errors.'+ext),dpi=220)
    plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(10.5,3.8),layout='constrained')
    panel(axes[0],'first_bug_wall_s','Time to first reported error (s)')
    panel(axes[1],'slowdown','Mean invocation slowdown over native (x)')
    axes[0].set_title('(a) First error discovery'); axes[1].set_title('(b) Invocation overhead')
    axes[0].text(.03,.97,'reorder_4: no error at depth 1',transform=axes[0].transAxes,va='top',fontsize=9)
    axes[1].legend(frameon=False)
    for ext in ['png','pdf','svg']: fig.savefig(folder/('depth_first_bug_and_slowdown.'+ext),dpi=220)
    plt.close(fig)

if __name__=='__main__':
    rows,summary=audit(); plots(summary)
