# MemFlow-Runner — Parallel Memory IP Characterization & Regression Flow Tool

A small Python CLI that orchestrates a multi-corner memory characterization sweep:
it generates Tcl and shell run-scripts per corner, dispatches them in parallel
with dependency-aware scheduling, parses timing / power / area (PPA) lines from
the logs, and diffs the results against a golden file for regression.

## What the code in this repo actually does

| Piece | What it does | Verified |
| --- | --- | --- |
| `memflow/gen.py` + `templates/` | Expands a sweep spec (words x bits x process x voltage x temperature) into one Tcl script and one bash wrapper per corner | Yes, unit tests |
| `memflow/dag.py` | Topological ordering with cycle detection; runs independent jobs in a thread pool, starts a stage only after its prerequisites pass, skips dependents of a failed job | Yes, unit tests (order, cycle, parallelism, failure skip) |
| `memflow/runner.py` | Runs the per-corner scripts locally, then a `collect` stage that depends on all of them. Has a `--submit` template hook (for example `bsub -K {script}` or `sbatch --wait {script}`) | Local path: yes. Batch hook: **not run** (no LSF or Slurm cluster here) |
| `memflow/ppa.py` | Parses `PPA delay_ps=... power_uw=... area_um2=...` and `STATUS PASS` from each log; malformed logs become `None` | Yes, unit tests |
| `memflow/report.py` | Golden-file diff with a relative tolerance, reporting PASS / FAIL / MISSING / NEW per corner | Yes, unit tests |

## Important limits (read this)

- The Tcl script is a **toy analytic model** (a few formulas of process, voltage,
  temperature and cell count). It is not a real SRAM or cache characterizer and
  no EDA tool, PDK or liberty file is used. It exists so the orchestration,
  parsing and regression flow can run end to end with `tclsh` alone.
- The PPA numbers are therefore synthetic. Do not read them as silicon data.
- LSF and Slurm dispatch is a command template only and has not been run on a cluster.
- No sweep-turnaround percentage is measured or claimed by this repo. The local
  pool runs on whatever cores the machine has.

## Run it

Needs Python 3.9+ and `tclsh` (package `tcl`). No pip dependencies.

```
python -m unittest discover -s tests -v
python -m memflow.cli run --spec examples/sweep.json --out out --workers 4
python -m memflow.cli golden --out out --to golden.json
python -m memflow.cli check --results out/results.json --golden golden.json
```

`examples/sweep.json` expands to 24 corners; `examples/golden.json` is the
result of a run on this model.

## CI

GitHub Actions installs `tcl`, runs the unit tests, and runs the example sweep.
