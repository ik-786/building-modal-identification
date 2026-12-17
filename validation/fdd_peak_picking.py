"""A complete, careful frequency-domain identifier: the method most people reach for first.

Frequency domain decomposition (Welch cross-spectral matrix, SVD at every
frequency line), peaks of the first singular value picked with a prominence
test, mode shape = first singular vector at the peak, damping from the
half-power bandwidth of the first singular value, and narrow peaks (machine
tones) rejected by their bandwidth. scripts/run_local.py requires it to score 0:
closely spaced modes share one peak of the first singular value, and
half-power damping from a windowed spectrum is biased.

    python fdd_peak_picking.py record.npz > modes.json
"""

from __future__ import annotations

import json
import sys

import numpy as np


def csd_matrix(y, fs, nseg):
    step = nseg // 2
    win = np.hanning(nseg)
    G = None
    count = 0
    for s in range(0, y.shape[0] - nseg + 1, step):
        X = np.fft.rfft(y[s:s + nseg] * win[:, None], axis=0)
        P = X[:, :, None] * np.conj(X[:, None, :])
        G = P if G is None else G + P
        count += 1
    f = np.fft.rfftfreq(nseg, 1 / fs)
    return f, G / count


def identify(y, fs, f_max):
    y = y - y.mean(axis=0)
    y = y / y.std(axis=0)
    nseg = int(2 ** np.ceil(np.log2(60 * fs)))     # about 0.017 Hz resolution
    f, G = csd_matrix(y, fs, nseg)
    U, s, _ = np.linalg.svd(G)
    s1 = s[:, 0]
    df = f[1] - f[0]
    modes = []
    for k in range(2, len(f) - 2):
        if not (0.2 < f[k] < f_max) or s1[k] < s1[k - 1] or s1[k] < s1[k + 1]:
            continue
        lo, hi = max(0, k - int(0.15 / df)), min(len(f), k + int(0.15 / df) + 1)
        if s1[k] < 2 * np.median(s1[lo:hi]):         # prominence over the local floor
            continue
        half = s1[k] / 2
        a = k
        while a > 0 and s1[a] > half:
            a -= 1
        b = k
        while b < len(f) - 1 and s1[b] > half:
            b += 1
        # interpolate the half-power crossings
        fa = f[a] + (half - s1[a]) / (s1[a + 1] - s1[a]) * df
        fb = f[b - 1] + (half - s1[b - 1]) / (s1[b] - s1[b - 1]) * df
        z = (fb - fa) / (2 * f[k])
        if fb - fa < 2.5 * df:                        # narrower than the window: a machine tone
            continue
        phi = U[k, :, 0]
        ang = 0.5 * np.angle(np.sum(phi * phi))
        v = (phi * np.exp(-1j * ang)).real
        v /= np.linalg.norm(v)
        modes.append({"frequency": float(f[k]), "damping": float(z), "shape": v.tolist()})
    return modes


def main() -> int:
    d = np.load(sys.argv[1])
    modes = identify(d["acc"].astype(float), float(d["fs"]), float(d["f_max"]))
    json.dump({"modes": modes}, sys.stdout, indent=1)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
