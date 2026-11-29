"""Observation hooks for process latency and PERIOD's own error/budget counters."""
import json, os, time
from rq3_timing import wrap_process

def record_bug(schedule, error_number):
    with open(os.environ['RQ3_BUG_OUT'],'a') as f:
        f.write(json.dumps(dict(schedule=schedule,error_number=error_number,
            search_elapsed_s=time.monotonic()-float(os.environ['RQ3_SEARCH_STARTED'])))+'\n')

def record_end(rounds, reached, errors):
    with open(os.environ['RQ3_END_OUT'],'w') as f:
        json.dump(dict(rounds=rounds,budget_reached=bool(reached),errors=errors),f)
