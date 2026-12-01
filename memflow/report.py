"""Regression report: compare parsed results to a golden JSON file."""
import json


def diff(results, golden, rel_tol=0.01):
    """Returns (rows, ok). Each row: (corner, 'PASS'|'FAIL'|'MISSING'|'NEW', detail)."""
    rows, ok = [], True
    for name, gold in sorted(golden.items()):
        cur = results.get(name)
        if cur is None:
            rows.append((name, "MISSING", "no valid result"))
            ok = False
            continue
        bad = []
        for k, g in gold.items():
            c = cur[k]
            if abs(c - g) > rel_tol * abs(g):
                bad.append(f"{k}: {c} vs golden {g}")
        if bad:
            rows.append((name, "FAIL", "; ".join(bad)))
            ok = False
        else:
            rows.append((name, "PASS", ""))
    for name in sorted(set(results) - set(golden)):
        rows.append((name, "NEW", "not in golden file"))
    return rows, ok


def render(rows):
    lines = [f"{s:8} {n}" + (f"  ({d})" if d else "") for n, s, d in rows]
    p = sum(1 for _, s, _ in rows if s == "PASS")
    lines.append(f"{p}/{len(rows)} PASS")
    return "\n".join(lines)


def load(path):
    return json.load(open(path))
