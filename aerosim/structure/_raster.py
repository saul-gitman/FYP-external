"""Periodic ideal honeycomb for the detailed gas and radiation methods."""

import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree

from aerosim.structure import honeycomb

WALL_PX = 4  # minimum drawn wall width in pixels


def image_of(structure):
    """Rasterize a periodic 4 × 4 block at 100 pixels per pitch, with lengths in metres."""
    d, t = structure["d"], structure["t"]
    pitch = d + t
    centres, (lx, ly) = honeycomb.block(pitch, 4)
    dx = pitch / 100
    nx, ny = round(lx / dx), round(ly / dx)
    centres[:, 1] *= ny * dx / ly  # stretch y by < 1 % so the block is a whole number of pixels
    ly = ny * dx
    # 3 × 3 periodic copies of the centres, so cells at the block edge see their real neighbours
    shifts = np.array([(a * lx, b * ly) for a in (-1, 0, 1) for b in (-1, 0, 1)])
    seeds = (centres[None, :, :] + shifts[:, None, :]).reshape(-1, 2)
    yy, xx = np.mgrid[0:ny, 0:nx]
    pts = np.column_stack([(xx.ravel() + 0.5) * dx, (yy.ravel() + 0.5) * dx])  # pixel centres

    # Each pixel belongs to its nearest cell centre (a). The wall it is closest to is the one
    # shared with the second-nearest centre (b): the perpendicular bisector of a-b.
    dist, k = cKDTree(seeds).query(pts, k=2)
    ca, cb = seeds[k[:, 0]], seeds[k[:, 1]]
    sep = np.linalg.norm(cb - ca, axis=1)
    gap = (dist[:, 1] ** 2 - dist[:, 0] ** 2) / (2 * sep)  # distance from pixel to that wall

    # Keep the real wall thickness for optical depth even when a wall spans < 4 pixels.
    t_draw = max(t, WALL_PX * dx)
    wall = (gap < t_draw / 2).reshape(ny, nx)
    return {
        "_s": np.where(wall, t / t_draw, 0.0),
        "_wall_t": np.where(wall, t, 0.0),
        "_dx": dx,
    }


def distance_to_wall(wall):
    """Distance (px) from each pixel centre to the nearest wall pixel, in the repeating picture."""
    if not wall.any():
        return np.full(wall.shape, np.inf)
    n = max(wall.shape) // 2  # pad with the neighbouring copies so edge pixels see their walls
    return distance_transform_edt(~np.pad(wall, n, mode="wrap"))[n:-n, n:-n]
