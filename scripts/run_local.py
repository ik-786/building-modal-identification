"""Runs the task's verifier on this machine, without Docker.

    python scripts/run_local.py --oracle          # reference identifier, expect reward 1
    python scripts/run_local.py --null            # no identifier, expect reward 0
    python scripts/run_local.py --wrong NAME      # reference with one plausible mistake, expect 0
    python scripts/run_local.py --fdd             # frequency-domain decomposition baseline, expect 0
    python scripts/run_local.py --solution FILE   # any candidate identifier
    python scripts/run_local.py --all             # all of the above, fails on any surprise
    python scripts/run_local.py --matrix          # which hidden building catches which mistake

It mirrors the container layout in a scratch directory (APP_DIR, TESTS_DIR,
LOGS_DIR). Docker is the reference way to run the task; this is for fast
iteration and for CI.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "validation"))
import wrong_identifiers  # noqa: E402

REFERENCE = ROOT / "solution" / "identify.py"
FDD = ROOT / "validation" / "fdd_peak_picking.py"
WRONG = wrong_identifiers.WRONG_IDENTIFIERS


def variant(name: str) -> str:
    w = next(w for w in WRONG if w.name == name)
    return wrong_identifiers.apply(REFERENCE.read_text(), [w])


def run(mode: str, name: str | None = None, candidate: Path | None = None, quiet: bool = False) -> int:
    with tempfile.TemporaryDirectory(prefix="oma_") as tmp:
        tmp = Path(tmp)
        app, tests, logs = tmp / "app", tmp / "tests", tmp / "logs"
        shutil.copytree(ROOT / "environment" / "app", app)
        shutil.copytree(ROOT / "tests", tests)
        env = {**os.environ, "APP_DIR": str(app), "TESTS_DIR": str(tests), "LOGS_DIR": str(logs)}
        if mode == "oracle":
            subprocess.run(["bash", str(ROOT / "solution" / "solve.sh")], env=env, check=True)
        elif mode == "wrong":
            (app / "identify.py").write_text(variant(name))
        elif mode == "candidate":
            shutil.copy(candidate, app / "identify.py")
        proc = subprocess.run(["bash", str(tests / "test.sh")], env=env, capture_output=True, text=True)
        reward = int((logs / "reward.txt").read_text().strip())
        if not quiet:
            print(proc.stdout[-3000:])
        return reward


def matrix() -> int:
    """Runs every identifier on every hidden building in-process and tabulates the failures."""
    sys.path.insert(0, str(ROOT / "tests"))
    from cases import CASES
    from score import check
    from simulate import simulate, true_modes
    records = {name: simulate(case).astype(float) for name, case in CASES.items()}
    candidates = [("reference", REFERENCE.read_text())]
    candidates += [(f"`{w.name}`", wrong_identifiers.apply(REFERENCE.read_text(), [w])) for w in WRONG]
    candidates += [("FDD + peak picking", FDD.read_text())]
    print("| identifier | " + " | ".join(f"`{n}`" for n in CASES) + " | caught by |")
    print("|---|" + "---|" * (len(CASES) + 1))
    problems = 0
    for label, code in candidates:
        ns = {"__name__": "candidate"}
        exec(compile(code, label, "exec"), ns)
        row = []
        for name, case in CASES.items():
            try:
                bad = check(true_modes(case), ns["identify"](records[name], case["fs"], case["f_max"]))
                row.append("**fails**" if bad else "-")
            except Exception:
                row.append("crash")
        n = sum(r != "-" for r in row)
        print(f"| {label} | " + " | ".join(row) + f" | {n} |", flush=True)
        problems += (label == "reference" and n > 0) or (label != "reference" and n == 0)
    return 1 if problems else 0


def main() -> int:
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--oracle", action="store_true")
    g.add_argument("--null", action="store_true")
    g.add_argument("--wrong", choices=[w.name for w in WRONG])
    g.add_argument("--fdd", action="store_true")
    g.add_argument("--solution", type=Path)
    g.add_argument("--all", action="store_true")
    g.add_argument("--matrix", action="store_true")
    a = p.parse_args()
    if a.matrix:
        return matrix()
    if a.all:
        failures = 0
        checks = [("oracle", None, None, 1), ("null", None, None, 0)]
        checks += [("wrong", w.name, None, 0) for w in WRONG] + [("candidate", "fdd", FDD, 0)]
        for mode, name, cand, want in checks:
            got = run(mode, name, cand, quiet=True)
            label = mode if name is None else f"{mode} {name}"
            print(f"{label:34s} reward {got} (want {want})  {'ok' if got == want else 'UNEXPECTED'}", flush=True)
            failures += got != want
        return 1 if failures else 0
    if a.solution or a.fdd:
        reward = run("candidate", candidate=a.solution or FDD)
    else:
        reward = run("oracle" if a.oracle else "null" if a.null else "wrong", a.wrong)
    print(f"reward: {reward}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
