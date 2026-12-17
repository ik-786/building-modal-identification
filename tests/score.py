"""Matches identified modes against the true modes of the simulated building."""

import math

import numpy as np

F_TOL = 0.01       # relative frequency error
Z_TOL = 0.35       # relative damping error
MAC_MIN = 0.90


def mac(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.dot(a, b) ** 2 / (np.dot(a, a) * np.dot(b, b)))


def check(true_modes, reported):
    """Returns a list of problems (empty if the identification is correct)."""
    problems = []
    used = set()
    for k, (f, z, phi) in enumerate(true_modes):
        best = None
        for j, m in enumerate(reported):
            if j in used:
                continue
            try:
                fr, zr = float(m["frequency"]), float(m["damping"])
                sh = np.asarray(m["shape"], float)
            except (KeyError, TypeError, ValueError):
                continue
            if not (math.isfinite(fr) and math.isfinite(zr)) or sh.shape != phi.shape or not np.all(np.isfinite(sh)):
                continue
            if abs(fr - f) / f > F_TOL or not np.any(sh):
                continue
            mc = mac(sh, phi)
            if mc >= MAC_MIN and (best is None or abs(fr - f) < abs(float(reported[best]["frequency"]) - f)):
                best = j
        if best is None:
            problems.append(f"mode {k + 1} at {f:.4f} Hz not identified (frequency within {F_TOL:.1%} and MAC >= {MAC_MIN})")
            continue
        used.add(best)
        zr = float(reported[best]["damping"])
        if abs(zr - z) / z > Z_TOL:
            problems.append(f"mode {k + 1} at {f:.4f} Hz: damping {zr:.4f}, true {z:.4f}")
    for j, m in enumerate(reported):
        if j not in used:
            freq = m.get("frequency") if isinstance(m, dict) else m
            problems.append(f"reported mode at {freq} Hz does not correspond to a structural mode")
    return problems
