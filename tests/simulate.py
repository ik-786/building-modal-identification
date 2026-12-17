"""Ambient vibration of a torsionally coupled shear building, simulated exactly.

Each floor has three degrees of freedom (x, y, rotation). Storey stiffness in
x and y is close, and the centre of stiffness is offset from the centre of
mass, so lateral and torsional modes couple and pairs of modes sit within a
few percent of each other. Damping is modal. The building is driven by
broadband random forces on every floor (and, in some cases, by a rotating
machine at constant speed). Accelerometers in x and y sit at two corners of
selected floors, with measurement noise.

The response is computed in modal coordinates with the exact discretisation
of each mode for a piecewise-constant load, so there is no integration error.
Everything is reproducible from the case's seed.
"""

from __future__ import annotations

import numpy as np


def building(case):
    n = case["floors"]
    m = case.get("mass", 4.0e5)               # kg per floor
    a, b = case.get("plan", (24.0, 18.0))     # plan dimensions, m
    J = m * (a * a + b * b) / 12.0
    kx = np.array(case["kx"], float) * 1e8    # storey stiffness, N/m
    ky = np.array(case["ky"], float) * 1e8
    ex, ey = case.get("ecc", (0.0, 0.0))      # stiffness centre offset from mass centre, m
    rk = case.get("rk", 7.5)                  # torsional radius of storey stiffness, m
    ndof = 3 * n
    M = np.zeros((ndof, ndof))
    K = np.zeros((ndof, ndof))
    for i in range(n):
        M[3 * i, 3 * i] = M[3 * i + 1, 3 * i + 1] = m
        M[3 * i + 2, 3 * i + 2] = J
    for s in range(n):                        # storey s connects floor s-1 (or ground) and floor s
        kt = (kx[s] + ky[s]) / 2 * rk * rk
        ks = np.array([[kx[s], 0.0, -kx[s] * ey],
                       [0.0, ky[s], ky[s] * ex],
                       [-kx[s] * ey, ky[s] * ex, kt + kx[s] * ey * ey + ky[s] * ex * ex]])
        idx = [3 * s, 3 * s + 1, 3 * s + 2]
        K[np.ix_(idx, idx)] += ks
        if s > 0:
            jdx = [3 * (s - 1), 3 * (s - 1) + 1, 3 * (s - 1) + 2]
            K[np.ix_(jdx, jdx)] += ks
            K[np.ix_(idx, jdx)] -= ks
            K[np.ix_(jdx, idx)] -= ks
    return M, K, (a, b)


def modes(case):
    M, K, _ = building(case)
    L = np.linalg.cholesky(M)
    Li = np.linalg.inv(L)
    w2, V = np.linalg.eigh(Li @ K @ Li.T)
    Phi = Li.T @ V                            # mass-normalised mode shapes
    omega = np.sqrt(w2)
    zeta = np.array([case["zeta"][k] if k < len(case["zeta"]) else case["zeta"][-1] for k in range(len(omega))])
    return omega, zeta, Phi


def sensor_matrix(case):
    """Rows: channels. Each sensor is (floor, corner, direction) with corner +1/-1 for x = +-a/2, y = +-b/2."""
    _, _, (a, b) = building(case)
    rows = []
    for floor, corner, d in case["sensors"]:
        r = np.zeros(3 * case["floors"])
        if d == "x":
            r[3 * floor] = 1.0
            r[3 * floor + 2] = -corner * b / 2      # x motion of a corner from rotation
        else:
            r[3 * floor + 1] = 1.0
            r[3 * floor + 2] = corner * a / 2
        rows.append(r)
    return np.array(rows)


def true_modes(case):
    """Frequencies (Hz), damping ratios and channel-space mode shapes below f_max."""
    omega, zeta, Phi = modes(case)
    S = sensor_matrix(case)
    out = []
    for k in range(len(omega)):
        f = omega[k] / (2 * np.pi)
        if f < case["f_max"]:
            out.append((f, zeta[k], S @ Phi[:, k]))
    return out


def simulate(case):
    rng = np.random.default_rng(case["seed"])
    fs, T = case["fs"], case["duration"]
    nt = int(round(fs * T))
    dt = 1.0 / fs
    omega, zeta, Phi = modes(case)
    n = len(omega)
    sub = 4                                   # loads change 4 times per sample
    h = dt / sub
    nsteps = nt * sub
    ndof = Phi.shape[0]
    # broadband floor loads: independent white noise per DOF, rotational loads scaled to the plan
    _, _, (a, b) = building(case)
    scale = np.array([1.0, 1.0, np.hypot(a, b) / 3] * case["floors"]) * case.get("force_rms", 2.0e4)
    q = np.zeros(n)
    qd = np.zeros(n)
    acc = np.zeros((nt, ndof))
    # exact discretisation per mode for constant modal force over h
    wd = omega * np.sqrt(1 - zeta ** 2)
    e = np.exp(-zeta * omega * h)
    c, s = np.cos(wd * h), np.sin(wd * h)
    A11 = e * (c + zeta * omega / wd * s)
    A12 = e * s / wd
    A21 = -e * omega ** 2 / wd * s
    A22 = e * (c - zeta * omega / wd * s)
    B1 = (1 - A11) / omega ** 2
    B2 = -A21 / omega ** 2
    harm = case.get("machine")               # (frequency Hz, force amplitude N, floor)
    chunk = 20000
    for start in range(0, nsteps, chunk):
        m_ = min(chunk, nsteps - start)
        F = rng.standard_normal((m_, ndof)) * scale
        if harm:
            fh, amp, fl = harm
            t = (start + np.arange(m_)) * h
            F[:, 3 * fl] += amp * np.sin(2 * np.pi * fh * t)
        P = F @ Phi                           # modal forces
        for k in range(m_):
            p = P[k]
            q, qd = A11 * q + A12 * qd + B1 * p, A21 * q + A22 * qd + B2 * p
            g = start + k
            if g % sub == sub - 1:
                qdd = p - 2 * zeta * omega * qd - omega ** 2 * q
                acc[g // sub] = Phi @ qdd
    S = sensor_matrix(case)
    y = acc @ S.T
    noise = case.get("noise", 0.05) * y.std(axis=0)
    y += rng.standard_normal(y.shape) * noise
    return y.astype(np.float32)


def channel_labels(case):
    return [f"L{floor + 1} {'NE' if corner > 0 else 'SW'} {d}" for floor, corner, d in case["sensors"]]


def write_record(case, path):
    """The file the identifier is given: accelerations, sampling rate, band of interest, channel names."""
    np.savez(path, acc=simulate(case), fs=np.float64(case["fs"]), f_max=np.float64(case["f_max"]),
             channels=np.array(channel_labels(case)))
