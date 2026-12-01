"""Parse per-corner logs into timing/power/area records."""
import glob
import os
import re

PPA_RE = re.compile(r"PPA delay_ps=([\d.]+) power_uw=([\d.]+) area_um2=([\d.]+)")


def parse_log(path):
    text = open(path).read()
    m = PPA_RE.search(text)
    if not m or "STATUS PASS" not in text:
        return None
    return {"delay_ps": float(m.group(1)), "power_uw": float(m.group(2)), "area_um2": float(m.group(3))}


def parse_dir(outdir):
    """Returns {corner_name: record or None for a failed/malformed log}."""
    res = {}
    for p in sorted(glob.glob(os.path.join(outdir, "*.log"))):
        res[os.path.basename(p)[:-4]] = parse_log(p)
    return res
