# Modal identification from ambient vibration: specification

## The structure and the measurements

Each record comes from a multi-storey building that is in service. Nobody shakes it on purpose:
wind, traffic and people moving through it excite every floor with broadband random forces. The
building is lightly damped (damping ratios of about 1 % to 3 %) and behaves linearly. Each floor
moves in x, y and in rotation about a vertical axis. The stiffness centre is not at the mass centre,
so lateral and torsional motion couple, and several pairs of modes are only 1 % to 2 % apart in
frequency.

Some buildings contain machinery (pumps, fans, chillers) that runs at a constant speed for the whole
record. A running machine puts a steady sinusoidal force into the floor it stands on. **A machine
is not a mode of the structure and must not be reported.**

Accelerometers measure horizontal acceleration in x and y at two corners of some of the floors.
Each channel also has some measurement noise.

## Input

`identify.py` gets one argument, the path of a `.npz` file (`numpy.load`) holding:

| key | contents |
|---|---|
| `acc` | float32 array, shape `(N, channels)`: acceleration samples, one column per channel |
| `fs` | sampling rate, Hz |
| `f_max` | upper end of the band of interest, Hz |
| `channels` | channel names such as `L3 NE x` (level 3, north-east corner, x direction). They are for your information only |

Records last between 25 and 40 minutes. Every mode of the building below `f_max` is excited and is
seen by the sensors.

## Output

Write a JSON object to standard output:

```json
{"modes": [{"frequency": 1.4712, "damping": 0.0123, "shape": [0.12, 0.31, ...]}, ...]}
```

Report one entry for each vibration mode of the building with a natural frequency below `f_max`,
in any order. Each entry has these fields:

* `frequency`: the undamped natural frequency `omega_n / (2 pi)`, in Hz.
* `damping`: the viscous damping ratio, as a fraction (0.02 means 2 %).
* `shape`: one real number per channel, in the channel order of `acc`. The mode shape is the
  displacement pattern seen at the sensors. Any scale and sign are fine.

Print nothing else to standard output.

## How an identification is judged

The true modes of the building are matched one to one with the reported modes. A reported mode
matches a true mode when all of these hold:

* its frequency is within 1 % of the true frequency;
* its shape has a modal assurance criterion of at least 0.90 with the true shape, where
  `MAC(a, b) = (a . b)^2 / ((a . a)(b . b))`;
* its damping ratio is within 35 % of the true damping ratio (relative).

The identification is correct only if every true mode is matched and every reported mode is used in a
match. A missing mode, an extra or duplicated mode, a machine reported as a mode, or a damping ratio
outside the tolerance all make the record fail.

## Environment

* Python 3.11 with numpy. The identifier runs with the standard library and numpy only. Every
  module it imports must come from one of them, and it cannot start processes or load native
  libraries.
* Each record must be processed in under 5 minutes on one CPU core.
