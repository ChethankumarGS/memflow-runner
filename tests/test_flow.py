import json
import os
import sys
import tempfile
import threading
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from memflow import cli, dag, gen, ppa, report, runner  # noqa: E402

SPEC = {"words": [64], "bits": [32], "process": ["SS", "TT"], "voltage": [0.8], "temp": [25, 125]}


class TestDag(unittest.TestCase):
    def test_topo_order_respects_deps(self):
        order = dag.topo_order({"a": set(), "b": {"a"}, "c": {"a", "b"}})
        self.assertEqual(order, ["a", "b", "c"])

    def test_cycle_detected(self):
        with self.assertRaises(dag.CycleError):
            dag.topo_order({"a": {"b"}, "b": {"a"}})

    def test_unknown_dependency(self):
        with self.assertRaises(KeyError):
            dag.topo_order({"a": {"zzz"}})

    def test_independent_nodes_run_in_parallel(self):
        active, peak, lock = 0, [0], threading.Lock()

        def work(n):
            nonlocal active
            with lock:
                active += 1
                peak[0] = max(peak[0], active)
            time.sleep(0.15)
            with lock:
                active -= 1
            return True

        st = dag.run_dag({"a": set(), "b": set(), "c": set(), "d": {"a", "b", "c"}}, work, max_workers=3)
        self.assertEqual(set(st.values()), {"ok"})
        self.assertGreaterEqual(peak[0], 2)

    def test_dependents_skipped_after_failure(self):
        st = dag.run_dag({"a": set(), "b": {"a"}, "c": {"b"}}, lambda n: n != "a")
        self.assertEqual(st, {"a": "failed", "b": "skipped", "c": "skipped"})


class TestGen(unittest.TestCase):
    def test_corner_count_and_names(self):
        cs = gen.corners(SPEC)
        self.assertEqual(len(cs), 4)
        self.assertEqual(len({c["name"] for c in cs}), 4)

    def test_scripts_written(self):
        with tempfile.TemporaryDirectory() as d:
            sh = gen.write_scripts(gen.corners(SPEC)[0], d)
            self.assertTrue(os.access(sh, os.X_OK))
            self.assertIn("tclsh", open(sh).read())


class TestEndToEnd(unittest.TestCase):
    def _sweep(self, d):
        return runner.run_sweep(gen.corners(SPEC), d, workers=2)

    def test_sweep_runs_and_parses(self):
        with tempfile.TemporaryDirectory() as d:
            st = self._sweep(d)
            self.assertEqual(set(st.values()), {"ok"})
            res = ppa.parse_dir(d)
            self.assertEqual(len(res), 4)
            self.assertTrue(all(v and v["delay_ps"] > 0 for v in res.values()))

    def test_slow_corner_has_higher_delay_than_fast(self):
        spec = dict(SPEC, process=["SS", "FF"], temp=[25])
        with tempfile.TemporaryDirectory() as d:
            runner.run_sweep(gen.corners(spec), d)
            r = ppa.parse_dir(d)
            ss = r["w64_b32_SS_0.8v_25c"]["delay_ps"]
            ff = r["w64_b32_FF_0.8v_25c"]["delay_ps"]
            self.assertGreater(ss, ff)

    def test_golden_pass_then_detects_regression(self):
        with tempfile.TemporaryDirectory() as d:
            self._sweep(d)
            res = ppa.parse_dir(d)
            rows, ok = report.diff(res, res)
            self.assertTrue(ok)
            gold = json.loads(json.dumps(res))
            first = sorted(gold)[0]
            gold[first]["delay_ps"] *= 1.10
            rows, ok = report.diff(res, gold)
            self.assertFalse(ok)
            self.assertEqual([r for r in rows if r[0] == first][0][1], "FAIL")

    def test_failed_log_is_reported_missing(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "bad.log"), "w").write("garbage")
            res = ppa.parse_dir(d)
            self.assertIsNone(res["bad"])
            rows, ok = report.diff(res, {"bad": {"delay_ps": 1.0}})
            self.assertFalse(ok)
            self.assertEqual(rows[0][1], "MISSING")

    def test_cli_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            spec = os.path.join(d, "spec.json")
            json.dump(SPEC, open(spec, "w"))
            out = os.path.join(d, "out")
            self.assertEqual(cli.main(["run", "--spec", spec, "--out", out, "--workers", "2"]), 0)
            gold = os.path.join(d, "gold.json")
            cli.main(["golden", "--out", out, "--to", gold])
            self.assertEqual(cli.main(["check", "--results", out + "/results.json", "--golden", gold]), 0)


if __name__ == "__main__":
    unittest.main()
