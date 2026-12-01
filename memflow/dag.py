"""Dependency-aware DAG scheduling with a parallel worker pool."""
from collections import deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait


class CycleError(ValueError):
    pass


def topo_order(deps):
    """deps: {node: set(of prerequisite nodes)}. Returns a valid order, raises CycleError."""
    indeg = {n: len(p) for n, p in deps.items()}
    for n, prereqs in deps.items():
        for p in prereqs:
            if p not in deps:
                raise KeyError(f"{n} depends on unknown node {p}")
    users = {n: [] for n in deps}
    for n, prereqs in deps.items():
        for p in prereqs:
            users[p].append(n)
    q = deque(sorted(n for n, d in indeg.items() if d == 0))
    out = []
    while q:
        n = q.popleft()
        out.append(n)
        for u in sorted(users[n]):
            indeg[u] -= 1
            if indeg[u] == 0:
                q.append(u)
    if len(out) != len(deps):
        raise CycleError("dependency cycle among: " + ", ".join(sorted(set(deps) - set(out))))
    return out


def run_dag(deps, work, max_workers=4):
    """Run work(node) for every node, starting a node only once all prerequisites
    succeeded. Independent nodes run in parallel. A failed node causes its
    dependents to be skipped. Returns {node: 'ok' | 'failed' | 'skipped'}."""
    topo_order(deps)  # validates
    status, running = {}, {}
    remaining = {n: set(p) for n, p in deps.items()}
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        while len(status) < len(deps):
            for n in sorted(remaining):
                if n in status or n in running.values():
                    continue
                if any(status.get(p) in ("failed", "skipped") for p in deps[n]):
                    status[n] = "skipped"
                elif all(status.get(p) == "ok" for p in deps[n]):
                    running[pool.submit(work, n)] = n
            if not running:
                if len(status) < len(deps):
                    # only skipped propagation left; loop again
                    continue
                break
            done, _ = wait(list(running), return_when=FIRST_COMPLETED)
            for f in done:
                n = running.pop(f)
                try:
                    status[n] = "ok" if f.result() is not False else "failed"
                except Exception:
                    status[n] = "failed"
    return status
