"""Shared morning-forest environment for S01-S05."""
import math, random
from lib import *

TREE_POS = Vector((0.0, 1.15, 0.0))
TREE_R = 0.38


def forest_env(sun_energy=6.0, haze=(0.50, 0.58, 0.60), clearing=4.5, n=110, debris=True, exclude=None, sun_rot=None):
    HAZE[0] = haze
    world_sky(zenith=(0.30, 0.45, 0.70), horizon=(0.95, 0.86, 0.68), ground=(0.10, 0.09, 0.07), strength=1.1)
    # low morning sun from back-left, so light rakes through the trunks toward camera
    return_sun = sun('sun', sun_rot or (math.radians(68), 0, math.radians(150)), energy=sun_energy, color=(1.0, 0.82, 0.60), angle=0.04)
    ground_plane()
    forest(rmin=clearing, rmax=70, n=n, seed=11,
           exclude=exclude or (lambda x, y: (abs(x) < 3.5 and -17 < y < 4) or (x * x + y * y < 20)))
    if debris:
        scatter_debris(90, (-6, 6, -6, 10), seed=4)
    return return_sun
