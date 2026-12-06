"""Timing hook for the archived RQ3 worker, Python 3.6 compatible."""
import json
import os
import re
import subprocess
import time

ASSERT = re.compile(br'Bug found!|Assertion .*failed|assertion .*failed', re.I)
INVALID = re.compile(br'sched_setattr.*error|Operation not permitted|Invalid argument|Permission denied|Traceback|Internal Error', re.I)

def classify(data, rc):
    return bool(ASSERT.search(data)), bool(INVALID.search(data))

def wrap_process(proc, started, schedule):
    original = proc.communicate
    recorded = [False]
    def communicate(*args, **kwargs):
        try:
            result = original(*args, **kwargs)
        except subprocess.TimeoutExpired:
            if not recorded[0]:
                append(None, True)
            raise
        if not recorded[0]:
            append(result, False)
        return result
    def append(result, timed):
        ended = time.monotonic()
        data = b'\n'.join(item for item in (result or []) if isinstance(item, bytes))
        bug, invalid = classify(data, proc.returncode)
        row = dict(seconds=ended-started, started_monotonic=started,
                   finished_monotonic=ended, schedule=schedule,
                   search_started_monotonic=float(os.environ['CPU_SEARCH_START']),
                   completed=not timed, timeout=timed, returncode=proc.returncode,
                   program_error=bug, tool_error=invalid)
        with open(os.environ['RQ3_TIMING_OUT'], 'a') as output:
            output.write(json.dumps(row, sort_keys=True)+'\n')
        recorded[0] = True
    proc.communicate = communicate
    return proc
