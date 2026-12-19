"""Guide offset in cents for the controlled continuous motions."""
import numpy as np


def motion(row, u):
    if row['kind'] == 'bend':
        return float(row['sweep_cents']) * np.clip(u / .34, 0, 1)
    if row['kind'] == 'vibrato':
        return 22 * np.sin(2 * np.pi * 5.4 * np.maximum(0, u))
    return 0.
