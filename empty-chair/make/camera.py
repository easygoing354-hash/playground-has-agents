"""Where the camera is. Blender and the frame maker both use this, so their pictures line up."""
import math

import numpy as np


def matrix(spec, u, t=None):
    """4x4 camera-to-world matrix in Blender's convention. With a time, adds a slight breath of movement."""
    (a, b), (c, d) = (tuple(np.array(p, float) for p in pair) for pair in spec['path'])
    eye, aim = a + (c - a) * u, b + (d - b) * u
    if t is not None:
        s = np.linalg.norm(aim - eye) * .0022
        eye = eye + np.array([math.sin(t * .9), 0, math.sin(t * 1.27 + 1)]) * .004
        aim = aim + np.array([math.sin(t * .7 + 2) + .4 * math.sin(t * 1.9), 0, math.sin(t * .83) + .4 * math.sin(t * 2.1 + 1)]) * s
    f = aim - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1])
    r /= np.linalg.norm(r)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = r, np.cross(r, f), -f, eye
    return m
