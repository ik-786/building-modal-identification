"""Plausible but wrong identifiers, each one edit away from the reference solution.

Each is what a competent implementation that skips one step of operational modal
analysis produces. scripts/run_local.py builds every variant from
solution/identify.py and requires it to score 0.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WrongIdentifier:
    name: str
    fixed: str
    broken: str
    what: str


WRONG_IDENTIFIERS = [
    WrongIdentifier("reports_machine_tone",
                    "        if z < 0.003:",
                    "        if z < -1.0:",
                    "keeps the undamped pole of a running machine as a structural mode"),
    WrongIdentifier("single_toeplitz_size",
                    "    return keep, tones_a + tones_b",
                    "    return a, tones_a + tones_b",
                    "trusts one stabilisation diagram instead of confirming modes with a second Toeplitz size"),
    WrongIdentifier("absolute_shapes",
                    "    v = v / np.linalg.norm(v)\n    k = np.argmax(np.abs(v))",
                    "    v = np.abs(v) / np.linalg.norm(v)\n    k = np.argmax(np.abs(v))",
                    "takes the magnitude of each shape component and loses the phase (sign)"),
    WrongIdentifier("real_part_shapes",
                    "    ang = 0.5 * np.angle(np.sum(phi * phi))",
                    "    ang = 0.0",
                    "takes the real part of the complex eigenvector without rotating it first"),
    WrongIdentifier("loose_stability",
                    "abs(f - g) / f < 0.005 and abs(z - w) < 0.25 * max(z, 0.002) + 0.002 and mac(phi, psi) > 0.98",
                    "abs(f - g) / f < 0.01 and abs(z - w) < 0.5 * max(z, 0.002) + 0.005 and mac(phi, psi) > 0.9",
                    "accepts poles as stable on loose criteria (1 % frequency, 50 % damping, MAC 0.9)"),
    WrongIdentifier("any_stable_cluster",
                    "    min_count = max(3, int(0.3 * len(orders)))",
                    "    min_count = 3",
                    "accepts any cluster of three stable poles as a mode"),
    WrongIdentifier("no_duplicate_merge",
                    "        if any(abs(m[\"frequency\"] - k[\"frequency\"]) / k[\"frequency\"] < 0.012 and mac(m[\"shape\"], k[\"shape\"]) > 0.8\n               for k in kept):\n            continue",
                    "        pass",
                    "reports a mode twice when its poles fall into two clusters"),
]


def apply(source: str, wrong: list[WrongIdentifier]) -> str:
    for w in wrong:
        if source.count(w.fixed) != 1:
            raise ValueError(f"{w.name}: anchor found {source.count(w.fixed)} times")
        source = source.replace(w.fixed, w.broken)
    return source
