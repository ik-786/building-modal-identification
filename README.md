# building-modal-identification

[![CI](https://github.com/ik-786/building-modal-identification/actions/workflows/ci.yml/badge.svg)](https://github.com/ik-786/building-modal-identification/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.11-blue) ![format](https://img.shields.io/badge/format-Terminal--Bench%20%2F%20Harbor-lightgrey) ![license](https://img.shields.io/badge/license-MIT-lightgrey)

An agent benchmark task in the [Terminal-Bench](https://www.tbench.ai/) / Harbor format, from structural
engineering: write an operational modal analysis tool. From nothing but ambient vibration recorded on a
building in normal use, it must find every vibration mode below a given frequency, with its natural
frequency, damping ratio and mode shape. It may use numpy only.

The agent gets a specification, one example record with the true modes of that building, and no
modal-analysis library. Its tool is run on 7 hidden buildings. Each building is simulated at grading time
from its structural model and seed, so the ground truth is exact: the modes of the eigenproblem that
produced the data. No reference output is involved. A building passes only if every mode is found within
1 % in frequency, 35 % in damping and 0.90 in MAC, and nothing else is reported.

## Why it is hard

Reading peaks off a spectrum gets the first few modes of a clean building. The hidden buildings are
built so that this, and most shortcuts, fail:

- **Closely spaced modes.** The stiffness centre is offset from the mass centre, so lateral and torsional
  modes couple. Every building has pairs of modes 1.0–1.9 % apart, with 1–3 % damping. Their resonance
  peaks overlap completely, so a spectral peak picker sees one mode where there are two, and its shape is
  a mixture of both. Separating them takes a parametric method (stochastic subspace identification or an
  equivalent) with enough covariance lags.
- **Machines.** Five records contain a pump, fan or chiller running at constant speed. Its tone is the
  sharpest peak in the spectrum, and a subspace method returns it as a perfect, undamped "mode". It must
  be recognised and left out. The tone also biases the covariances, so the reference removes it and
  identifies again.
- **Spurious poles.** At high model orders, subspace identification fits noise. A few of those poles stay
  stable across orders, drift slowly in frequency and look like real modes with low damping. One extra
  pole fails the building. The reference keeps only modes that a stabilisation diagram built from a
  second Toeplitz size confirms.
- **Damping.** Damping is the hardest modal parameter to estimate. Half-power bandwidths from windowed
  spectra are biased by leakage and by the neighbouring mode. The task allows 35 %, and simple methods
  still miss it.
- **Complex shapes.** Identified eigenvectors are complex. Taking the real part without rotating them, or
  taking magnitudes, gives shapes that fail the MAC test for closely spaced modes.

## How it is graded

![How the task is graded](docs/grading.svg)

For each hidden building, [`tests/test_outputs.py`](tests/test_outputs.py):

1. simulates the record from the building's definition ([`tests/cases.py`](tests/cases.py)) with
   [`tests/simulate.py`](tests/simulate.py), a torsionally coupled shear-building model integrated mode by
   mode with the exact discretisation, so there is no integration error;
2. runs `/app/identify.py record.npz` through [`tests/sandbox.py`](tests/sandbox.py). Every imported module
   must come from the standard library or numpy, and processes, ctypes and network are refused;
3. matches the reported modes one to one with the true modes below `f_max`
   ([`tests/score.py`](tests/score.py)).

Nothing about the hidden buildings is stored as data. A tool cannot pass by remembering answers.

## Hidden buildings

| building | channels | record | modes | closest pair | machine |
|---|---|---|---|---|---|
| `six_storey_office` | 12 | 30 min at 40 Hz | 9 below 8 Hz | 1.9 % | 5.5 Hz |
| `eight_storey_hotel` | 16 | 40 min at 30 Hz | 7 below 6 Hz | 1.7 % | none |
| `five_storey_lab_with_pump` | 12 | 40 min at 50 Hz | 7 below 7 Hz | 1.6 % | 3.95 Hz |
| `seven_storey_stiff_core` | 12 | 30 min at 40 Hz | 7 below 8 Hz | 6.6 % | none, 10 % sensor noise |
| `six_storey_with_chiller` | 12 | 40 min at 40 Hz | 7 below 7 Hz | 1.0 % | 2.4 Hz |
| `six_storey_office_second_day` | 12 | 30 min at 40 Hz | 9 below 8 Hz | 1.9 % | 5.5 Hz |
| `five_storey_lab_pump_night` | 12 | 40 min at 50 Hz | 7 below 7 Hz | 1.6 % | 3.95 Hz |

The last two are second records of two of the buildings: same structure, different excitation and noise.
Both are records on which spurious poles appear.

## Validation

`python scripts/run_local.py --all` runs the verifier on the reference solution, on no solution, on 7
wrong identifiers (each the reference with one edit, [`validation/wrong_identifiers.py`](validation/wrong_identifiers.py))
and on a complete frequency-domain decomposition identifier with peak picking and half-power damping
([`validation/fdd_peak_picking.py`](validation/fdd_peak_picking.py)). The reference scores 1. Every other
candidate scores 0.

| identifier | hidden buildings it fails |
|---|---|
| `reports_machine_tone`: keeps the machine's undamped pole as a mode | 5 of 7 |
| `single_toeplitz_size`: trusts one stabilisation diagram | 1 of 7 |
| `absolute_shapes`: magnitudes of the shape components | 7 of 7 |
| `real_part_shapes`: real part of the eigenvector without rotation | 4 of 7 |
| `loose_stability`: 1 % / 50 % / MAC 0.9 stability criteria | 2 of 7 |
| `any_stable_cluster`: any three stable poles make a mode | 3 of 7 |
| `no_duplicate_merge`: a mode split over two clusters is reported twice | 2 of 7 |
| FDD + peak picking + half-power damping | 7 of 7 |

The reference was also run on four further seeds of every hidden building (28 records) and on the
shipped example. It identified every mode with no extra ones each time, so it passes with margin and
not by luck of the seed. `python scripts/run_local.py --matrix` prints the full table of which building
catches which mistake.

## Layout

```text
instruction.md                  the task statement the agent sees
task.toml                       metadata and time limits
environment/Dockerfile          python:3.11-slim with numpy and pytest
environment/app/docs/SPEC.md    the specification
environment/app/examples/       one record and the true modes of its building
solution/identify.py            reference solution: SSI-COV, stabilisation, tone removal, cross-check
solution/solve.sh               installs it as /app/identify.py
tests/test.sh                   runs the verifier, writes /logs/verifier/reward.txt (1 = pass)
tests/test_outputs.py           simulates each hidden building and scores the identification
tests/simulate.py               building model and exact ambient-vibration simulation
tests/cases.py                  the hidden buildings
tests/score.py                  one-to-one matching of modes
tests/sandbox.py                standard library and numpy only
validation/                     wrong identifiers and the FDD baseline
dev/make_example.py             writes and checks the shipped example
scripts/run_local.py            runs the task without Docker
```

## Running it

With Docker:

```bash
docker build -t task-env environment
# reference solution, expect 1
docker run --rm -v "$PWD/tests:/tests" -v "$PWD/solution:/solution" task-env \
  bash -c "bash /solution/solve.sh && bash /tests/test.sh; cat /logs/verifier/reward.txt"
# no solution, expect 0
docker run --rm -v "$PWD/tests:/tests" task-env bash -c "bash /tests/test.sh; cat /logs/verifier/reward.txt"
```

Without Docker (Python 3.11, numpy 2.1 and pytest), from the repository root:

```bash
python scripts/run_local.py --oracle
python scripts/run_local.py --solution my_identify.py
python scripts/run_local.py --all
python scripts/run_local.py --matrix
```

## Notes

- The building model and the reference solution are public in this repository, so the task suits
  demonstration and agent development, not contamination-free evaluation. For a private benchmark, keep
  `tests/`, `solution/` and `validation/` out of any public copy.
- The buildings are synthetic, but the setting is the standard one in structural health monitoring:
  output-only identification from ambient vibration with corner accelerometers, as in the literature on
  covariance-driven SSI (Peeters and De Roeck, 1999) and on harmonic components in OMA.

## Related

- [can-dbc-decoder-task](https://github.com/ik-786/can-dbc-decoder-task): decode CAN and J1939 traces
  with a DBC file, checked against cantools.
- [bit-exact-cfd-speedup](https://github.com/ik-786/bit-exact-cfd-speedup): make a Navier-Stokes solver
  4.5x faster with bit-identical output.
- [fortran-fatigue-port](https://github.com/ik-786/fortran-fatigue-port): port a 1990s Fortran fatigue
  program to Python, matching its reports character for character.
- [water-network-sim-repair](https://github.com/ik-786/water-network-sim-repair): repair a water network
  simulator with 11 regime-specific defects.

## License

MIT
