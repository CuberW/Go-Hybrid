#!/usr/bin/env python3
"""Spike 5 bench analysis: median and spread of timings, peak allocs/op."""
import re
import sys
from collections import defaultdict

RUST_INNER = 1 << 20


def main(path):
    pat = re.compile(
        r"^Benchmark(\S+?)(?:-\d+)?\s+\d+\s+([\d.]+) ns/op\s+(\d+) B/op\s+(\d+) allocs/op")
    runs = defaultdict(list)
    peak_allocs = defaultdict(int)
    with open(path, encoding="utf-8") as bench:
        for line in bench:
            m = pat.match(line)
            if m:
                name = m.group(1)
                runs[name].append(float(m.group(2)))
                # E1-E3 are ceilings: a later run cannot erase an overrun.
                peak_allocs[name] = max(peak_allocs[name], int(m.group(4)))

    print(f"{'benchmark':24} {'median ns/op':>13} {'min':>10} {'max':>10} {'max allocs/op':>13}")
    med = {}
    for name in sorted(runs):
        v = sorted(runs[name])
        n = len(v)
        m = v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2
        med[name] = m
        print(f"{name:24} {m:13.2f} {v[0]:10.2f} {v[-1]:10.2f} {peak_allocs[name]:13d}")

    print("\nderived:")
    if "OkPath" in med:
        print(f"  E1 ok path            = {med['OkPath']:.2f} ns/op, {peak_allocs['OkPath']} max allocs/op (wrapped)")
    if "WideDirect" in med:
        print(f"  E1 direct crossing    = {med['WideDirect']:.2f} ns/op, {peak_allocs['WideDirect']} max allocs/op")
    if "ErrSentinel" in med:
        print(f"  E2 sentinel error     = {med['ErrSentinel']:.2f} ns/op, {peak_allocs['ErrSentinel']} max allocs/op")
    if "ErrDynamic" in med:
        print(f"  E3 dynamic error      = {med['ErrDynamic']:.2f} ns/op, {peak_allocs['ErrDynamic']} max allocs/op")
    if "RustResultLoop" in med:
        print(f"  E6 rust Result (ok)   = {med['RustResultLoop'] / RUST_INNER:.3f} ns/iter")
    if "RustResultLoopErr" in med:
        print(f"  E6 rust Result (err)  = {med['RustResultLoopErr'] / RUST_INNER:.3f} ns/iter")
    if "GoNativeOk" in med and "OkPath" in med:
        print(f"  crossing overhead vs native (T,error) = {med['OkPath'] - med['GoNativeOk']:.2f} ns (wrapped API)")


if __name__ == "__main__":
    main(sys.argv[1])
