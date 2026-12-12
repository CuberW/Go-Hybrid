"""Regression tests for the Spike 5 benchmem summary."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ANALYZER = Path(__file__).resolve().parents[1] / "spikes/spike5-errors/work/analyze.py"


class AllocationSummaryTests(unittest.TestCase):
    def analyze(self, samples):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "bench.out"
            path.write_text("".join(
                f"Benchmark{name}-2 100000 {ns} ns/op {16 * n} B/op {n} allocs/op\n"
                for name, ns, n in samples
            ), encoding="utf-8")
            return subprocess.check_output(
                [sys.executable, str(ANALYZER), str(path)], text=True)

    def test_budget_overruns_survive_reordering(self):
        # One over-budget run among ten. Keep timing and allocation
        # statistics independent, including the two E1 benchmarks.
        samples = [
            (name, i + 1, budget + (i == 0))
            for i in range(10)
            for name, budget in (("OkPath", 0), ("WideDirect", 0),
                                 ("ErrSentinel", 0), ("ErrDynamic", 1))
        ]
        report = self.analyze(samples)
        self.assertEqual(report, self.analyze(reversed(samples)))
        table, derived = report.split("derived:")
        self.assertIn("max allocs/op", table)
        for name, label, peak in (("OkPath", "E1 ok path", 1),
                                  ("WideDirect", "E1 direct crossing", 1),
                                  ("ErrSentinel", "E2 sentinel error", 1),
                                  ("ErrDynamic", "E3 dynamic error", 2)):
            with self.subTest(benchmark=name):
                self.assertRegex(table, rf"(?m)^{name}\s+5\.50\s+1\.00\s+10\.00\s+{peak}$")
                self.assertRegex(derived, rf"{label}\s+= 5\.50 ns/op, {peak} max allocs/op")

    def test_stable_counts_remain_per_benchmark(self):
        report = self.analyze([("OkPath", 3, 0), ("ErrDynamic", 8, 1)] * 3)
        self.assertIn("3.00 ns/op, 0 max allocs/op", report)
        self.assertIn("8.00 ns/op, 1 max allocs/op", report)
