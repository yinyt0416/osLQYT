"""Rebuild formal statistics, figures, and readable evidence from raw pairs."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import statistics
import re

p=argparse.ArgumentParser()
p.add_argument('run',type=Path)
a=p.parse_args()
root=a.run.resolve()
rows=[json.loads(f.read_text()) for f in sorted((root/'formal').glob('*/pair.json'))]
if len(rows)!=18: raise RuntimeError('Expected 18 formal pairs, found '+str(len(rows)))
audit=[]
for pairfile in sorted((root/'formal').glob('*/pair.json')):
    folder=pairfile.parent
    row=json.loads(pairfile.read_text())
    events=[json.loads(line) for line in (folder/'Period'/'executions.jsonl').read_text().splitlines()]
    native_events=[json.loads(line) for line in (folder/'native'/'executions.jsonl').read_text().splitlines()]
    unique={}
    for e in events:
        if e['schedule']>0: unique.setdefault(e['schedule'],e)
    bugs=[e for e in unique.values() if e['program_error'] and e['completed'] and not e['tool_error']]
    first=min(bugs,key=lambda e:e['finished_monotonic']) if bugs else None
    clean=re.sub(r'\x1b\[[0-9;]*m','',(folder/'Period'/'search.log').read_text(errors='replace'))
    log_ids=[int(s) for s in re.findall(r'Errors/\d+_(\d+)_assertion',clean)]
    checks={'native_calls_match':len(native_events)==20==row['native_calls'],
            'schedule_count_matches':len(unique)==row['schedules'],
            'positive_durations':all(e['seconds']>0 for e in events+native_events),
            'first_assertion_matches_log':bool(first and log_ids and first['schedule']==log_ids[0]==row['first_bug_schedule']),
            'first_time_recomputed':bool(first and abs(first['finished_monotonic']-first['search_started_monotonic']-row['first_bug_s'])<1e-8),
            'search_finished_marker':('End Testing!' in clean)==(row['search_status']=='OK')}
    audit.append({'pair':str(folder.relative_to(root)),'checks':checks,'raw_calls':len(events),'unique_schedules':len(unique)})
    if not all(checks.values()): raise RuntimeError('Raw evidence mismatch '+str(audit[-1]))
(root/'audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
metrics=['cpu_warmup','cpu_native','cpu_period','native_s','period_s','slowdown','first_bug_s','first_bug_schedule','search_wall_s','schedules']
summaries=[]
for load in (0,2,4):
    group=[r for r in rows if r['load']==load]
    if len(group)!=6: raise RuntimeError('Six pairs required at each load')
    summary={'load':load,'n':len(group),'detected':sum(r['first_bug_schedule'] is not None for r in group),
             'completed':sum(r['search_status']=='OK' for r in group),
             'aligned':sum(r['assertion_alignment'] for r in group),
             'tool_errors':sum(r['tool_errors'] for r in group),
             'target_timeouts':sum(r['target_timeouts'] for r in group)}
    for metric in metrics:
        values=[r[metric] for r in group if r[metric] is not None]
        summary[metric+'_n']=len(values)
        summary[metric+'_mean']=statistics.mean(values) if values else None
        summary[metric+'_sd']=statistics.stdev(values) if len(values)>1 else None
    summaries.append(summary)
for name,data in [('pairs.csv',rows),('summary.csv',summaries)]:
    with (root/name).open('w',encoding='utf-8-sig',newline='') as output:
        writer=csv.DictWriter(output,fieldnames=list(data[0]));writer.writeheader();writer.writerows(data)
(root/'summary.json').write_text(json.dumps(summaries,indent=2),encoding='utf-8')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False})
for metric,label,name in [('first_bug_s','Time to first target assertion (s)','first_bug_time'),('slowdown','Mean target invocation / same-load native','slowdown')]:
    fig,ax=plt.subplots(figsize=(6.4,4.4))
    for s in summaries:
        values=[r[metric] for r in rows if r['load']==s['load'] and r[metric] is not None]
        offsets=[-.12,-.07,-.02,.02,.07,.12]
        ax.scatter([s['load']+offsets[i] for i in range(len(values))],values,s=30,color='#477590',alpha=.8,label='Independent pairs' if s['load']==0 else None)
    ax.errorbar([0,2,4],[s[metric+'_mean'] for s in summaries],yerr=[s[metric+'_sd'] for s in summaries],fmt='o-',capsize=5,color='#b25536',label='Mean ± sample SD')
    ax.set(xticks=[0,2,4],xlabel='Background CPU processes',ylabel=label,title='PERIOD reorder_4 · six paired rounds per load')
    ax.grid(axis='y',alpha=.2);ax.legend();fig.tight_layout()
    fig.savefig(root/(name+'.png'),dpi=180);fig.savefig(root/(name+'.pdf'));plt.close(fig)

lines=['PERIOD 后台 CPU 负载扩展实验结果','运行时间 2026-12-06，时区 Asia/Shanghai','',
'实验对象为 SCTBench reorder_4。0、2、4 个后台 yes 计算进程各完成 6 组配对。',
'每组包含 1 次 PERIOD 搜索和 20 次 native 调用。深度 3，预算 10000，搜索上限 300 秒，单次调用上限 5 秒。',
'WSL2 临时设为四 CPU，容器和后台任务共享全部四 CPU。六轮顺序为 024、240、402、420、204、042。',
'奇数轮先 native，偶数轮先 PERIOD。每次启动后台进程后热身 10 秒。','',
'每轮先计算单次受控调用均值与同档 native 均值的比值，再用六个独立比值计算均值和样本标准差。',
'首次检出耗时包含搜索启动、准备与到首次目标断言的时间，以单调时钟测量并与错误调度文件名核对。',
'重复执行的相同调度编号保留在原始 JSONL 中，主统计取每个编号首次受控调用。','']
for s in summaries:
    def fmt(key):return '%.6f ± %.6f'%(s[key+'_mean'],s[key+'_sd']) if s[key+'_mean'] is not None else 'NA'
    lines += ['后台进程数 %d，独立配对数 %d'%(s['load'],s['n']),
        '  目标断言检出 %d/6，完整搜索 %d/6，编号与日志对齐 %d/6'%(s['detected'],s['completed'],s['aligned']),
        '  热身 CPU 忙碌率 %s %%；PERIOD 阶段 CPU 忙碌率 %s %%'%(fmt('cpu_warmup'),fmt('cpu_period')),
        '  native 单次调用 %s 秒；PERIOD 单次调用 %s 秒'%(fmt('native_s'),fmt('period_s')),
        '  同档 slowdown %s 倍；首次检出 %s 秒'%(fmt('slowdown'),fmt('first_bug_s')),
        '  首次检出调度编号 %s；总调度数 %s'%(fmt('first_bug_schedule'),fmt('schedules')),
        '  搜索总墙钟时间 %s 秒；工具错误 %d，目标超时 %d'%(fmt('search_wall_s'),s['tool_errors'],s['target_timeouts']),'']
zero,four=summaries[0],summaries[2]
change=lambda key:100*(four[key+'_mean']/zero[key+'_mean']-1)
lines += ['对照与解释',
'4 个后台进程相对空闲档，首次检出平均耗时变化 %+.2f%%，单次调用 slowdown 变化 %+.2f%%。'%(change('first_bug_s'),change('slowdown')),
'native 单次调用变化 %+.2f%%，PERIOD 单次调用变化 %+.2f%%。'%(change('native_s'),change('period_s')),
'满负载下检出等待时间增加，同时 native 的增幅更大，因此相对倍数下降。两侧绝对延迟共同说明了比值变化。',
'各档首次检出调度编号分别为 '+str({load:[r['first_bug_schedule'] for r in rows if r['load']==load] for load in (0,2,4)})+'。',
'本例在这些负载下仍能完成界内搜索并检出目标断言，首次触发位置和等待时间对负载敏感。',
'根据上述两侧绝对延迟与比值共同判断负载影响。deadline 调度可能影响普通后台进程获得 CPU 的机会，机制解释需要结合实测利用率。',
'本实验检验了论文 Figure 7 相关开销指标在共享 CPU 条件下的变化。测量包含目标进程启动及 launcher 成本。',
'结果限定到本机 WSL2/Docker、该程序和这些参数。native 的短时调用使比值容易受启动与系统噪声影响。',
'每秒 CPU 采样可能无法覆盖短于一秒的 native 阶段，summary.csv 同时给出有效采样对应的轮数。',
'CPU 样本阶段按采样结束时标记，阶段切换附近的一个采样区间可能同时覆盖前后两个阶段。热身利用率用于核查负载档位。',
'试跑及亲和性失败记录保留用于环境诊断，正式统计采用 valid/formal 的 18 组。','',
'证据入口',
'formal/round_XX_loadY/pair.json 逐组结果',
'formal/round_XX_loadY/Period/search.log 搜索与错误调度记录',
'formal/round_XX_loadY/Period/executions.jsonl 原始逐次受控调用',
'formal/round_XX_loadY/native/ 原始普通执行与计时',
'formal/round_XX_loadY/cpu_samples.csv 带阶段标记的逐秒 CPU 记录',
'pairs.csv、summary.csv、summary.json 可复算统计',
'first_bug_time.png 和 slowdown.png 展示六个独立轮次及样本标准差',
'论文 https://wcventure.github.io/pdf/ICSE2022_PERIOD.pdf']
(root/'结果说明.txt').write_text('\n'.join(lines),encoding='utf-8-sig')
for load in (0,2,4):
    s=next(s for s in summaries if s['load']==load)
    selected=[r for r in rows if r['load']==load]
    text=['PERIOD CPU load experiment - ACTUAL RECORDED RESULTS',str(root),'',
          'Background processes: %d | CPUs: 4 | Independent pairs: 6'%load,
          'Target assertions: %d/6 | Complete searches: %d/6'%(s['detected'],s['completed']),
          'First assertion schedule: %.3f | Schedules: %.3f'%(s['first_bug_schedule_mean'],s['schedules_mean']),
          'First assertion time: %.6f +/- %.6f s'%(s['first_bug_s_mean'],s['first_bug_s_sd']),
          'Same-load slowdown: %.3f +/- %.3f x'%(s['slowdown_mean'],s['slowdown_sd']),
          'CPU busy during warmup: %.2f %%'%s['cpu_warmup_mean'],
          'CPU busy during PERIOD: %.2f %%'%s['cpu_period_mean'],
          'Tool errors: %d | Target timeouts: %d'%(s['tool_errors'],s['target_timeouts']),'',
          'round  first_bug_s  slowdown  status  alignment']
    for r in selected:text.append('%5d  %11.6f  %8.3f  %6s  %s'%(r['round'],r['first_bug_s'],r['slowdown'],r['search_status'],r['assertion_alignment']))
    text += ['','Source: formal/round_XX_load%d/pair.json'%load,'Raw assertions and schedules: Period/search.log','Raw time samples: Period/executions.jsonl']
    (root/('load%d_evidence.txt'%load)).write_text('\n'.join(text),encoding='utf-8-sig')
manifest={str(f.relative_to(root)):hashlib.sha256(f.read_bytes()).hexdigest() for f in root.rglob('*') if f.is_file() and f.name!='sha256.json' and 'browser_profile' not in f.parts}
(root/'sha256.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(json.dumps(summaries,indent=2))
