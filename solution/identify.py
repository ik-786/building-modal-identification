"""Operational modal analysis by covariance-driven stochastic subspace identification.

    python identify.py record.npz > modes.json

Steps: output covariances for lags 1..2i, block Toeplitz matrix, SVD, a
state-space model for each model order, poles to frequency and damping,
a stabilisation diagram across orders, and clustering of the stable poles
into modes. A pole with (near) zero damping is a machine running at constant
speed, not the structure: its tone is fitted and subtracted from every
channel and the record is identified again. Modes are kept only if the
diagrams of two Toeplitz sizes agree on them, which removes the slowly
drifting noise poles of high model orders. Mode shapes are the observed
eigenvectors rotated to be as real as possible, averaged over the cluster.
"""

from __future__ import annotations

import json
import sys

import numpy as np


def covariances(y: np.ndarray, maxlag: int) -> np.ndarray:
    N, l = y.shape
    nfft = 1 << int(np.ceil(np.log2(2 * N)))
    Y = np.fft.rfft(y, n=nfft, axis=0)
    R = np.empty((maxlag + 1, l, l))
    norm = (N - np.arange(maxlag + 1))[:, None]
    for a in range(l):
        # column a of every lag: R[k][:, a] = E[y(t+k) y_a(t)]
        R[:, :, a] = np.fft.irfft(Y * np.conj(Y[:, a:a + 1]), n=nfft, axis=0)[:maxlag + 1] / norm
    return R


def ssi_poles(y, fs, i, orders):
    l = y.shape[1]
    R = covariances(y, 2 * i)
    T = np.zeros((l * i, l * i))
    for r in range(i):
        for c in range(i):
            T[r * l:(r + 1) * l, c * l:(c + 1) * l] = R[i + r - c]
    U, s, _ = np.linalg.svd(T)
    out = []
    for n in orders:
        O = U[:, :n] * np.sqrt(s[:n])
        A = np.linalg.pinv(O[:-l]) @ O[l:]
        C = O[:l]
        lam, psi = np.linalg.eig(A)
        mu = np.log(lam.astype(complex)) * fs
        poles = []
        for k in range(n):
            if mu[k].imag <= 0:
                continue
            f = abs(mu[k]) / (2 * np.pi)
            z = -mu[k].real / abs(mu[k])
            phi = C @ psi[:, k]
            poles.append((f, z, phi))
        out.append((n, poles))
    return out


def mac(a, b):
    return abs(np.vdot(a, b)) ** 2 / (np.vdot(a, a).real * np.vdot(b, b).real)


def realise(phi):
    """Rotate a complex shape to be as real as possible and normalise it."""
    ang = 0.5 * np.angle(np.sum(phi * phi))
    v = (phi * np.exp(-1j * ang)).real
    v = v / np.linalg.norm(v)
    k = np.argmax(np.abs(v))
    return v * np.sign(v[k])


def refine_frequency(y, fs, f0):
    """Frequency of a pure tone near f0: maximise the summed periodogram on a fine grid."""
    N = y.shape[0]
    t = np.arange(N) / fs
    T = N / fs

    def power(f):
        e = np.exp(-2j * np.pi * f * t)
        return float(np.sum(np.abs(y.T @ e) ** 2))

    f, step = f0, 2.0 / T
    for _ in range(4):
        grid = f + step * np.linspace(-1, 1, 21)
        p = [power(g) for g in grid]
        k = int(np.argmax(p))
        f = grid[k]
        step /= 8
    return f


def remove_tone(y, fs, f):
    """Least-squares fit and subtract a sinusoid of frequency f from every channel."""
    t = np.arange(y.shape[0]) / fs
    X = np.column_stack([np.cos(2 * np.pi * f * t), np.sin(2 * np.pi * f * t)])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    return y - X @ coef


def cross_checked(y, fs, f_max):
    """Identify with two Toeplitz sizes and keep only the modes both agree on.

    A real mode does not depend on how many covariance lags go into the Toeplitz
    matrix; the spurious, slowly drifting poles that noise produces at high model
    orders do.
    """
    a, tones_a = _identify_once(y, fs, f_max, i=int(round(1.5 * fs)))
    b, tones_b = _identify_once(y, fs, f_max, i=int(round(1.0 * fs)))
    keep = [m for m in a
            if any(abs(m["frequency"] - k["frequency"]) / m["frequency"] < 0.01
                   and mac(m["shape"], k["shape"]) > 0.9 for k in b)]
    return keep, tones_a + tones_b


def identify(y, fs, f_max):
    y = y - y.mean(axis=0)
    y = y / y.std(axis=0)
    modes, tones = cross_checked(y, fs, f_max)
    if not tones:
        return modes
    # a constant-speed machine leaves a pure tone in every channel; its pole is not a mode,
    # and the tone also corrupts the covariances, so take it out and identify again
    done = []
    for f in sorted(tones):
        if any(abs(f - g) < 0.01 for g in done):
            continue
        done.append(f)
        y = remove_tone(y, fs, refine_frequency(y, fs, f))
    y = y / y.std(axis=0)
    modes, _ = cross_checked(y, fs, f_max)
    return modes


def _identify_once(y, fs, f_max, i=None):
    if i is None:
        i = int(round(2.0 * fs))  # covariance lags up to 4 s
    orders = list(range(20, 161, 4))
    diagram = ssi_poles(y, fs, i, orders)
    # stable poles: a pole with a close match (frequency, damping, shape) at the previous order
    stable = []
    for (n0, p0), (n1, p1) in zip(diagram, diagram[1:]):
        for f, z, phi in p1:
            if not (0 < f < f_max * 1.05) or not (-0.01 < z < 0.2):
                continue
            for g, w, psi in p0:
                if abs(f - g) / f < 0.005 and abs(z - w) < 0.25 * max(z, 0.002) + 0.002 and mac(phi, psi) > 0.98:
                    stable.append((f, z, phi))
                    break
    # cluster stable poles into modes
    stable.sort(key=lambda p: p[0])
    clusters = []
    for f, z, phi in stable:
        for c in clusters:
            if abs(f - c["f"]) / c["f"] < 0.004 and max(mac(phi, m[2]) for m in c["members"][-8:]) > 0.9:
                c["members"].append((f, z, phi))
                c["f"] = float(np.median([m[0] for m in c["members"]]))
                break
        else:
            clusters.append({"f": f, "phi": phi, "members": [(f, z, phi)]})
    min_count = max(3, int(0.3 * len(orders)))
    modes = []
    tones = []
    for c in clusters:
        if len(c["members"]) < min_count:
            continue
        fs_ = np.array([m[0] for m in c["members"]])
        zs = np.array([m[1] for m in c["members"]])
        f = float(np.median(fs_))
        z = float(np.median(zs))
        if f >= f_max:
            continue
        if z < 0.003:
            tones.append(f)  # a harmonic (constant-speed machine), not a structural mode
            continue
        shapes = [realise(m[2]) for m in c["members"]]
        ref = shapes[int(np.argmin(np.abs(fs_ - f)))]
        avg = np.mean([v * np.sign(np.dot(v, ref)) for v in shapes], axis=0)
        modes.append({"frequency": f, "damping": z, "shape": (avg / np.linalg.norm(avg)).tolist(),
                      "count": len(c["members"])})
    # two clusters that are the same mode: keep the one seen at more orders
    modes.sort(key=lambda m: -m["count"])
    kept = []
    for m in modes:
        if any(abs(m["frequency"] - k["frequency"]) / k["frequency"] < 0.012 and mac(m["shape"], k["shape"]) > 0.8
               for k in kept):
            continue
        kept.append(m)
    modes = sorted(kept, key=lambda m: m["frequency"])
    for m in modes:
        del m["count"]
    return modes, tones


def main() -> int:
    d = np.load(sys.argv[1])
    y = d["acc"].astype(float)
    modes = identify(y, float(d["fs"]), float(d["f_max"]))
    json.dump({"modes": modes}, sys.stdout, indent=1)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
