#!/usr/bin/env python3
import argparse
import resource
import subprocess
import time
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument("--output", required=True)
parser.add_argument("command", nargs=argparse.REMAINDER)
args = parser.parse_args()
command = args.command[1:] if args.command[:1] == ["--"] else args.command
if not command:
    parser.error("missing command after --")

started = time.monotonic()
completed = subprocess.run(command)
wall = time.monotonic() - started
usage = resource.getrusage(resource.RUSAGE_CHILDREN)
Path(args.output).write_text(
    f"wall_s={wall:.6f}\nmax_rss_kb={usage.ru_maxrss}\nexit_code={completed.returncode}\n",
    encoding="utf-8",
)
raise SystemExit(completed.returncode)
