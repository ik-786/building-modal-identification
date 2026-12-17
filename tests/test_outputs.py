"""Verifier for the operational modal analysis task.

Every hidden building is simulated here, at grading time, from its definition
and seed (tests/cases.py, tests/simulate.py), so no record is stored anywhere
the agent could see. /app/identify.py gets only the record; its modes are
matched one to one against the building's true modes below f_max
(tests/score.py): frequency within 1 %, damping within 35 % of the true value,
MAC of the shape at least 0.90, and no modes that are not there.

The identifier runs inside sandbox.py: standard library and numpy only, no
subprocesses, no ctypes, no network.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cases import CASES  # noqa: E402
from score import check  # noqa: E402
from simulate import true_modes, write_record  # noqa: E402

APP = Path(os.environ.get("APP_DIR", "/app"))
IDENTIFIER = APP / "identify.py"
TIME_LIMIT = 300


@pytest.mark.parametrize("name", list(CASES))
def test_identify(name, tmp_path):
    assert IDENTIFIER.exists(), "/app/identify.py does not exist"
    case = CASES[name]
    record = tmp_path / "record.npz"
    write_record(case, record)
    proc = subprocess.run([sys.executable, "-I", str(HERE / "sandbox.py"), str(IDENTIFIER), str(record)],
                          capture_output=True, text=True, timeout=TIME_LIMIT, cwd=tmp_path)
    assert proc.returncode == 0, f"identify.py exited with {proc.returncode}: {proc.stderr[-1500:]}"
    try:
        out = json.loads(proc.stdout)
        reported = out["modes"]
        assert isinstance(reported, list) and all(isinstance(m, dict) for m in reported)
    except (ValueError, KeyError, TypeError, AssertionError):
        pytest.fail("stdout is not a JSON object with a list of modes: " + proc.stdout[:300])
    problems = check(true_modes(case), reported)
    assert not problems, f"{name}: " + "; ".join(problems[:6])


def test_cases_present():
    assert len(CASES) >= 7
