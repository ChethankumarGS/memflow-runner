"""Generate per-corner Tcl and shell run-scripts for a memory characterization sweep."""
import itertools
import os
import string

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(os.path.dirname(HERE), "templates")


def corners(spec):
    """spec: {'words': [...], 'bits': [...], 'process': [...], 'voltage': [...], 'temp': [...]}.
    Returns one dict per (words, bits, process, voltage, temp) combination, with a stable name."""
    keys = ["words", "bits", "process", "voltage", "temp"]
    out = []
    for combo in itertools.product(*(spec[k] for k in keys)):
        c = dict(zip(keys, combo))
        c["name"] = "w{words}_b{bits}_{process}_{voltage}v_{temp}c".format(**c)
        out.append(c)
    return out


def _render(template_name, mapping):
    with open(os.path.join(TEMPLATES, template_name)) as fh:
        return string.Template(fh.read()).substitute(mapping)


def write_scripts(corner, outdir):
    """Write run_<name>.tcl and run_<name>.sh into outdir; return the .sh path."""
    os.makedirs(outdir, exist_ok=True)
    tcl = os.path.join(outdir, f"{corner['name']}.tcl")
    sh = os.path.join(outdir, f"{corner['name']}.sh")
    log = os.path.join(outdir, f"{corner['name']}.log")
    with open(tcl, "w") as fh:
        fh.write(_render("characterize.tcl.tpl", corner))
    with open(sh, "w") as fh:
        fh.write(_render("run.sh.tpl", dict(corner, tcl=tcl, log=log)))
    os.chmod(sh, 0o755)
    return sh
