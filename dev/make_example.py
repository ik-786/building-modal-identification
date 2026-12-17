"""Writes the worked example shipped to the agent in environment/app/examples.

    python dev/make_example.py          # write the example record and its true modes
    python dev/make_example.py --check  # the reference solution must identify them

The example building is not one of the hidden ones.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "solution"))
from cases import corners  # noqa: E402
from score import check  # noqa: E402
from simulate import true_modes, write_record  # noqa: E402

EXAMPLE = dict(
    floors=4, kx=[6, 5.6, 5, 4.2], ky=[6.1, 5.7, 5.1, 4.3], ecc=(0.7, 0.3), rk=6.0,
    zeta=[0.012, 0.014, 0.016, 0.02, 0.02, 0.025], sensors=corners((1, 2, 3)),
    f_max=7.0, fs=40.0, duration=1500.0, seed=909, machine=(4.4, 3e4, 3))

OUT = ROOT / "environment" / "app" / "examples"


def main() -> int:
    record, modes_file = OUT / "example_record.npz", OUT / "example_modes.json"
    if "--check" in sys.argv:
        import numpy as np
        from identify import identify
        d = np.load(record)
        got = identify(d["acc"].astype(float), float(d["fs"]), float(d["f_max"]))
        want = json.loads(modes_file.read_text())["modes"]
        problems = check([(m["frequency"], m["damping"], np.array(m["shape"])) for m in want], got)
        print("\n".join(problems) or f"reference identifies all {len(want)} modes of the example")
        return 1 if problems else 0
    OUT.mkdir(parents=True, exist_ok=True)
    write_record(EXAMPLE, record)
    modes = [{"frequency": round(float(f), 6), "damping": float(z), "shape": [round(float(v), 6) for v in s / abs(s).max()]}
             for f, z, s in true_modes(EXAMPLE)]
    modes_file.write_text(json.dumps({"modes": modes}, indent=1) + "\n")
    print(f"wrote {record.name} ({record.stat().st_size / 1e6:.1f} MB) and {len(modes)} true modes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
