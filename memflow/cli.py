import argparse
import json
import sys

from . import gen, ppa, report, runner


def main(argv=None):
    ap = argparse.ArgumentParser(prog="memflow")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="generate scripts, run the sweep, write results.json")
    r.add_argument("--spec", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--workers", type=int, default=4)
    r.add_argument("--submit", help="batch submit template, e.g. 'bsub -K {script}'")
    c = sub.add_parser("check", help="compare results.json to a golden file")
    c.add_argument("--results", required=True)
    c.add_argument("--golden", required=True)
    g = sub.add_parser("golden", help="write a golden file from an output directory")
    g.add_argument("--out", required=True)
    g.add_argument("--to", required=True)
    a = ap.parse_args(argv)

    if a.cmd == "run":
        cs = gen.corners(json.load(open(a.spec)))
        status = runner.run_sweep(cs, a.out, a.workers, a.submit)
        res = ppa.parse_dir(a.out)
        json.dump(res, open(a.out + "/results.json", "w"), indent=1, sort_keys=True)
        bad = [n for n, s in status.items() if s != "ok"]
        print(f"{len(cs)} corners, {len(status) - len(bad)} stages ok, failed/skipped: {bad or 'none'}")
        return 1 if bad else 0
    if a.cmd == "golden":
        res = ppa.parse_dir(a.out)
        json.dump({k: v for k, v in res.items() if v}, open(a.to, "w"), indent=1, sort_keys=True)
        return 0
    rows, ok = report.diff(report.load(a.results), report.load(a.golden))
    print(report.render(rows))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
