# Identify the vibration modes of buildings from ambient vibration records

Write `/app/identify.py`. It is an operational modal analysis tool:

```
python /app/identify.py record.npz > modes.json
```

The record holds multi-channel acceleration measured on a building in normal use. Nothing shakes
the building on purpose, and some of the buildings contain machines running at constant speed. From
that record alone, the tool must report every vibration mode of the building below the frequency
`f_max` given in the file. For each mode it reports the natural frequency, the damping ratio and the
mode shape at the sensors.

`/app/docs/SPEC.md` defines the input file, the output format and how a result is judged.
`/app/examples` holds one record (`example_record.npz`) and the true modes of that building
(`example_modes.json`).

Your tool will be run on records from other buildings that you have not seen. Several of them have
modes that are only 1–2 % apart in frequency, and several have machinery running. A record passes
only if every mode is found, with the right frequency (within 1 %), damping ratio (within 35 %) and
shape (MAC ≥ 0.90), and nothing else is reported.

Use a single file. During grading it may import only the Python 3.11 standard library and numpy.
