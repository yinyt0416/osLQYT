"""Restore archived measured binaries into a configured PERIOD Linux container.

Set RQ3_CONTAINER_ROOT to a new path and RQ3_PREPARED to that path + /prepared
before invoking run_depth.py. The measured binaries require Linux x86_64.
"""
import json, os, subprocess
from pathlib import Path
from run_depth import PACKAGE, DOCKER, CONTAINER, ROOT, command

if __name__=='__main__':
    prepared=os.environ.get('RQ3_PREPARED',ROOT+'/prepared')
    command([DOCKER,'exec',CONTAINER,'mkdir','-p','/tmp/rq3-depth',prepared])
    command([DOCKER,'cp',str(PACKAGE/'scripts')+'/.',CONTAINER+':/tmp/rq3-depth/'])
    command([DOCKER,'cp',str(PACKAGE/'sources/prepared_subjects')+'/.',CONTAINER+':'+prepared+'/'])
    for subject in ['CS_account','CS_reorder_4','CS_token_ring']:
        command([DOCKER,'exec',CONTAINER,'chmod','+x',prepared+'/'+subject+'/instrumented',prepared+'/'+subject+'/native'])
    info=command([DOCKER,'exec',CONTAINER,'env','LC_ALL=C.UTF-8','python3',
        '/tmp/rq3-depth/depth_worker.py','--root',ROOT,'--install'])
    print(info)
    print('Set RQ3_PREPARED='+prepared+' before running run_depth.py')
