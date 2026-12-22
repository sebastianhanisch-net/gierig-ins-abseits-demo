"""gia_rng ist die wortgleiche Kopie der Linien-Zufallsquelle: hier gegen eine reine Python-Rechnung von SplitMix64 geprüft."""

import numpy as np

import gia_rng

MASKE = (1 << 64) - 1


def rein(seed: int, idx: int) -> int:
    z = (seed + (idx + 1) * 0x9E3779B97F4A7C15) & MASKE
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASKE
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASKE
    return z ^ (z >> 31)


def test_referenzwerte():
    assert tuple(rein(0, i) for i in range(3)) == gia_rng.REFERENZ_SEED0
    assert [int(x) for x in gia_rng.splitmix_u64(0, np.arange(3))] == list(gia_rng.REFERENZ_SEED0)


def test_index_setzt_strom_lauf_und_zaehler_zusammen():
    assert int(gia_rng.index(38, 1, 5)) == (38 << 48) | (1 << 32) | 5
    for seed, strom, lauf, zaehler in ((1, 38, 0, 0), (1234567, 38, 2, 99), (7, 30, 0, 2 ** 31)):
        assert int(gia_rng.roh(seed, strom, lauf, zaehler)) == rein(seed, (strom << 48) | (lauf << 32) | zaehler)


def test_uniform_und_ganzzahl_in_den_grenzen():
    u = gia_rng.uniform(3, 38, 0, np.arange(1000))
    assert u.min() >= 0 and u.max() < 1
    g = gia_rng.ganzzahl(3, 38, 0, np.arange(1000), 7)
    assert set(g.tolist()) == set(range(7))
