"""The hidden buildings. Data is simulated at grading time from these definitions."""

def corners(floors, dirs=("x", "y")):
    return [(f, c, d) for f in floors for c in (1, -1) for d in dirs]


CASES = {
    "six_storey_office": dict(
        floors=6, kx=[9, 8.5, 8, 7, 6, 5], ky=[9.2, 8.7, 8.2, 7.15, 6.1, 5.1], ecc=(0.6, 0.4),
        zeta=[0.012, 0.015, 0.02, 0.018, 0.025, 0.02, 0.03], sensors=corners((1, 3, 5)),
        f_max=8.0, fs=40.0, duration=1800.0, seed=101, machine=(5.5, 3e4, 4)),
    "eight_storey_hotel": dict(
        floors=8, kx=[11, 10.5, 10, 9, 8, 7, 6, 5], ky=[11.3, 10.7, 10.3, 9.2, 8.2, 7.2, 6.1, 5.1],
        ecc=(0.4, 0.9), zeta=[0.01, 0.012, 0.012, 0.02, 0.02, 0.022, 0.025], sensors=corners((2, 4, 6, 7)),
        f_max=6.0, fs=30.0, duration=2400.0, seed=202, noise=0.08),
    "five_storey_lab_with_pump": dict(
        floors=5, kx=[7, 7, 6.5, 6, 5], ky=[7.1, 7.05, 6.6, 6.1, 5.05], ecc=(0.8, 0.2), rk=6.5,
        zeta=[0.012, 0.015, 0.015, 0.018, 0.02, 0.02], sensors=corners((0, 2, 4)),
        f_max=7.0, fs=50.0, duration=2400.0, seed=303, machine=(3.95, 6e4, 3)),
    "seven_storey_stiff_core": dict(
        floors=7, kx=[14, 13, 12, 11, 10, 9, 8], ky=[12, 11.2, 10.5, 9.5, 8.6, 7.8, 7.0], ecc=(1.2, 0.5),
        rk=9.0, zeta=[0.02, 0.02, 0.025, 0.02, 0.03, 0.03], sensors=corners((2, 4, 6), ("x", "y")),
        f_max=8.0, fs=40.0, duration=1800.0, seed=404, noise=0.1),
    "six_storey_with_chiller": dict(
        floors=6, kx=[8, 7.8, 7.4, 6.8, 6, 5.2], ky=[8.15, 7.9, 7.5, 6.9, 6.1, 5.3], ecc=(0.3, 0.7),
        zeta=[0.012, 0.012, 0.015, 0.015, 0.018, 0.02], sensors=corners((1, 3, 5)),
        f_max=7.0, fs=40.0, duration=2400.0, seed=505, machine=(2.4, 4e4, 5)),
}

# second records of two of the buildings, on other days: the structure is the same,
# the excitation and noise are not
CASES["six_storey_office_second_day"] = dict(CASES["six_storey_office"], seed=1101)
CASES["five_storey_lab_pump_night"] = dict(CASES["five_storey_lab_with_pump"], seed=3303)
