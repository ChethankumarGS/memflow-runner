"""Dispatch generated run-scripts: local worker pool, or a batch-scheduler command template."""
import os
import shlex
import subprocess

from . import dag, gen


def build_graph(corner_list):
    """characterize jobs are independent; 'collect' depends on all of them."""
    deps = {c["name"]: set() for c in corner_list}
    deps["collect"] = set(c["name"] for c in corner_list)
    return deps


def local_runner(script):
    return subprocess.run(["bash", script], capture_output=True).returncode == 0


def batch_runner(script, submit_template):
    """submit_template e.g. 'bsub -K {script}' or 'sbatch --wait {script}'. Not exercised
    in the tests or CI (no LSF/Slurm cluster here): the command is only formatted and run."""
    cmd = shlex.split(submit_template.format(script=script))
    return subprocess.run(cmd, capture_output=True).returncode == 0


def run_sweep(corner_list, outdir, workers=4, submit_template=None):
    scripts = {c["name"]: gen.write_scripts(c, outdir) for c in corner_list}

    def work(node):
        if node == "collect":
            return all(os.path.exists(s.replace(".sh", ".log")) for s in scripts.values())
        if submit_template:
            return batch_runner(scripts[node], submit_template)
        return local_runner(scripts[node])

    return dag.run_dag(build_graph(corner_list), work, max_workers=workers)
