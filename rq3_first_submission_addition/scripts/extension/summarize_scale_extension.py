#!/usr/bin/env python3
import csv
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


source = Path(sys.argv[1])
output = Path(sys.argv[2]) if len(sys.argv) > 2 else source.with_name("rq3_scale_summary.csv")
rows = list(csv.DictReader(source.open(encoding="utf-8")))
groups = defaultdict(list)
for row in rows:
    groups[row["subject"]].append(row)

fields = [
    "subject", "scale", "total_rounds", "valid_rounds", "completion_rate", "timeout_rounds",
    "native_wall_median_s", "period_wall_median_s", "slowdown_median",
    "slowdown_min", "slowdown_max", "schedules_median",
    "first_bug_schedule_median", "error_events_median", "period_max_rss_median_kb",
]

summary = []
for subject, items in sorted(groups.items(), key=lambda pair: int(pair[1][0]["scale"])):
    valid = [row for row in items if row["status"] == "OK" and number(row["slowdown_wall"]) is not None]
    def values(field, selected=valid):
        return [v for row in selected if (v := number(row[field])) is not None]
    slowdowns = values("slowdown_wall")
    first_bugs = values("first_bug_schedule", items)
    record = {
        "subject": subject,
        "scale": items[0]["scale"],
        "total_rounds": len(items),
        "valid_rounds": len(valid),
        "completion_rate": len(valid) / len(items),
        "timeout_rounds": sum(row["status"] == "TIMEOUT" for row in items),
        "native_wall_median_s": statistics.median(values("native_wall_s", items)) if values("native_wall_s", items) else "NA",
        "period_wall_median_s": statistics.median(values("period_wall_s")) if values("period_wall_s") else "NA",
        "slowdown_median": statistics.median(slowdowns) if slowdowns else "NA",
        "slowdown_min": min(slowdowns) if slowdowns else "NA",
        "slowdown_max": max(slowdowns) if slowdowns else "NA",
        "schedules_median": statistics.median(values("schedules_completed", items)) if values("schedules_completed", items) else "NA",
        "first_bug_schedule_median": statistics.median(first_bugs) if first_bugs else "NA",
        "error_events_median": statistics.median(values("errors", items)) if values("errors", items) else 0,
        "period_max_rss_median_kb": statistics.median(values("period_max_rss_kb", items)) if values("period_max_rss_kb", items) else "NA",
    }
    summary.append(record)

with output.open("w", newline="", encoding="utf-8") as handle:
    writer = csv.DictWriter(handle, fieldnames=fields)
    writer.writeheader()
    writer.writerows(summary)

json_path = output.with_suffix(".json")
json_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
print(output)
print(json_path)
